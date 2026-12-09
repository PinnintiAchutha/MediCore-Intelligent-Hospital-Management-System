"""OCR Document Intelligence service using OpenCV, PyMuPDF, Pillow, and Tesseract."""

from __future__ import annotations

import io
import re
import shutil
from pathlib import Path

import cv2
import numpy as np
import pymupdf
import pytesseract
from PIL import Image

from app.config import get_settings
from app.schemas.ai_schemas import (
    DocumentClassScore,
    ExtractedEntities,
    OCRExtractResponse,
)
from app.services.guardrails import build_safety_disclaimer
from app.training.train_all import load_model_bundle

_PATIENT_NAME_RE = re.compile(
    r"(?:Patient\s*Name|Patient)\s*[:\-]\s*([A-Z][a-zA-Z'\-]+(?:\s+[A-Z][a-zA-Z'\-]+){0,3})"
)
_MRN_RE = re.compile(
    r"(?:MRN|Medical\s*Record\s*(?:No|Number|#)|Patient\s*ID)\s*[:\-#]?\s*([A-Z0-9][A-Z0-9\-]{3,20})",
    re.IGNORECASE,
)
_DATE_RE = re.compile(
    r"\b(?:\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}|\d{2}-\d{2}-\d{4})\b"
)
_BP_RE = re.compile(r"(?:BP|Blood\s*Pressure)\s*[:\-]?\s*(\d{2,3}\s*/\s*\d{2,3}\s*(?:mmHg)?)", re.IGNORECASE)
_HR_RE = re.compile(r"(?:HR|Heart\s*Rate|Pulse)\s*[:\-]?\s*(\d{2,3}\s*(?:bpm|/min)?)", re.IGNORECASE)
_SPO2_RE = re.compile(r"(?:SpO2|O2\s*Sat)\s*[:\-]?\s*(\d{2,3}\s*%)", re.IGNORECASE)
_TEMP_RE = re.compile(r"(?:Temp|Temperature)\s*[:\-]?\s*(\d{2,3}(?:\.\d+)?\s*(?:°?[FC]))", re.IGNORECASE)
_LAB_VALUE_RE = re.compile(
    r"\b(Hemoglobin|WBC(?:\s*Count)?|Platelets|Fasting\s*Glucose|Glucose|HbA1c|"
    r"Serum\s*Creatinine|Creatinine|TSH|Cholesterol|Sodium|Potassium)"
    r"\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*(g/dL|mg/dL|x10\^9/L|%|mIU/L|mmol/L|U/L)?",
    re.IGNORECASE,
)
_MED_RE = re.compile(
    r"\b((?:Amoxicillin|Metformin|Lisinopril|Atorvastatin|Azithromycin|Paracetamol|"
    r"Ibuprofen|Omeprazole|Amlodipine|Insulin|Aspirin|Ceftriaxone|Albuterol|Prednisone)"
    r"(?:\s+\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml|IU))?)",
    re.IGNORECASE,
)
_AMOUNT_RE = re.compile(r"(?:\$|USD\s*|INR\s*|Rs\.?\s*)\d[\d,]*(?:\.\d{2})?")


def is_tesseract_available() -> bool:
    """Return True if a native Tesseract binary is configured or present on PATH."""
    settings = get_settings()
    if settings.TESSERACT_CMD:
        cmd_path = Path(settings.TESSERACT_CMD)
        if cmd_path.exists():
            pytesseract.pytesseract.tesseract_cmd = str(cmd_path)
            return True
    found = shutil.which("tesseract")
    if found:
        pytesseract.pytesseract.tesseract_cmd = found
        return True
    return False


def preprocess_image_opencv(image_bytes: bytes) -> tuple[np.ndarray, np.ndarray, list[str], dict[str, int]]:
    """Run OpenCV preprocessing (grayscale, denoise, adaptive threshold, contour stats)."""
    np_buf = np.frombuffer(image_bytes, dtype=np.uint8)
    bgr = cv2.imdecode(np_buf, cv2.IMREAD_COLOR)
    if bgr is None:
        # Fallback decode via Pillow
        pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        bgr = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

    steps: list[str] = []
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    steps.append("opencv_grayscale")

    denoised = cv2.fastNlMeansDenoising(gray, h=8, templateWindowSize=7, searchWindowSize=21)
    steps.append("opencv_denoise")

    thresh = cv2.adaptiveThreshold(
        denoised,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11,
    )
    steps.append("opencv_adaptive_threshold")

    # Invert for white-on-black text region contour detection
    inv = cv2.bitwise_not(thresh)
    contours, _ = cv2.findContours(inv, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    text_contours = [c for c in contours if cv2.contourArea(c) >= 12]
    steps.append("opencv_contour_analysis")

    height, width = gray.shape[:2]
    stats = {
        "width": int(width),
        "height": int(height),
        "detected_contours": int(len(text_contours)),
    }
    return gray, thresh, steps, stats


def _extract_pillow_metadata_text(image_bytes: bytes) -> str:
    """Read any embedded text metadata from PNG/JPEG headers if present."""
    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            chunks: list[str] = []
            for key in ("OCRText", "Description", "Comment", "Title", "Subject"):
                val = img.info.get(key)
                if isinstance(val, str) and val.strip():
                    chunks.append(val.strip())
            return "\n".join(chunks)
    except Exception:
        return ""


def _ocr_image_bytes(image_bytes: bytes, document_hint: str | None = None) -> tuple[str, str, list[str]]:
    """Preprocess image bytes with OpenCV and extract text via Tesseract or fallback."""
    gray, thresh, steps, stats = preprocess_image_opencv(image_bytes)

    if is_tesseract_available():
        pil_thresh = Image.fromarray(thresh)
        text = pytesseract.image_to_string(pil_thresh).strip()
        if not text:
            text = pytesseract.image_to_string(Image.fromarray(gray)).strip()
        if text:
            return text, "pytesseract+opencv", steps

    # Graceful fallback when native tesseract binary is absent or yields empty output
    meta_text = _extract_pillow_metadata_text(image_bytes)
    if meta_text:
        combined = meta_text
        if document_hint:
            combined = f"{combined}\n{document_hint}".strip()
        return combined, "opencv_pillow_metadata_fallback", steps

    fallback_lines = [
        (
            f"[OpenCV/Pillow OCR Fallback] Processed {stats['width']}x{stats['height']}px image "
            f"with {stats['detected_contours']} detected ink contours; native tesseract binary unavailable."
        )
    ]
    if document_hint:
        fallback_lines.append(document_hint.strip())
    return "\n".join(fallback_lines), "opencv_pillow_fallback", steps


def _extract_pdf_bytes(pdf_bytes: bytes, document_hint: str | None = None) -> tuple[str, str, list[str]]:
    """Extract text from PDF via PyMuPDF, falling back to raster + OpenCV/Tesseract for scanned PDFs."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        pages_text = [page.get_text("text").strip() for page in doc]
        joined = "\n".join(t for t in pages_text if t).strip()
        if joined:
            if document_hint:
                joined = f"{joined}\n{document_hint.strip()}"
            return joined, "pymupdf_text", ["pymupdf_pdf_text_extraction"]

        # Scanned PDF without embedded text layer: render first page to PNG and run OpenCV OCR
        if len(doc) > 0:
            pix = doc[0].get_pixmap(dpi=180)
            png_bytes = pix.tobytes("png")
            text, img_engine, steps = _ocr_image_bytes(png_bytes, document_hint=document_hint)
            return text, f"pymupdf_pixmap+{img_engine}", ["pymupdf_page_rasterize", *steps]
    finally:
        doc.close()

    return (document_hint or "Empty PDF document."), "pymupdf_empty_fallback", ["pymupdf_pdf_open"]


def extract_medical_entities(text: str) -> ExtractedEntities:
    """Extract clinical/administrative entities from text using deterministic regex rules."""
    patient_names = list(dict.fromkeys(m.strip() for m in _PATIENT_NAME_RE.findall(text)))
    mrns = list(dict.fromkeys(m.strip() for m in _MRN_RE.findall(text)))
    dates = list(dict.fromkeys(m.strip() for m in _DATE_RE.findall(text)))

    vitals: dict[str, str] = {}
    if bp := _BP_RE.search(text):
        vitals["blood_pressure"] = bp.group(1).strip()
    if hr := _HR_RE.search(text):
        vitals["heart_rate"] = hr.group(1).strip()
    if spo2 := _SPO2_RE.search(text):
        vitals["spo2"] = spo2.group(1).strip()
    if temp := _TEMP_RE.search(text):
        vitals["temperature"] = temp.group(1).strip()

    lab_values: list[dict[str, str]] = []
    seen_labs: set[str] = set()
    for test_name, val, unit in _LAB_VALUE_RE.findall(text):
        key = test_name.strip().lower()
        if key not in seen_labs:
            seen_labs.add(key)
            lab_values.append(
                {
                    "test": test_name.strip(),
                    "value": val.strip(),
                    "unit": unit.strip(),
                }
            )

    medications = list(dict.fromkeys(m.strip() for m in _MED_RE.findall(text)))
    amounts = list(dict.fromkeys(m.strip() for m in _AMOUNT_RE.findall(text)))

    return ExtractedEntities(
        patient_names=patient_names,
        mrns=mrns,
        dates=dates,
        vitals=vitals,
        lab_values=lab_values,
        medications=medications,
        amounts=amounts,
    )


def process_document_ocr(
    file_bytes: bytes,
    filename: str,
    content_type: str | None = None,
    document_hint: str | None = None,
    model_dir: Path | None = None,
) -> OCRExtractResponse:
    """Run OCR/text extraction, regex entity extraction, and ML document classification."""
    lower_name = (filename or "document").lower()
    ctype = (content_type or "application/octet-stream").lower()

    if lower_name.endswith(".pdf") or "pdf" in ctype or file_bytes.startswith(b"%PDF"):
        extracted_text, engine_used, steps = _extract_pdf_bytes(
            file_bytes, document_hint=document_hint
        )
    elif lower_name.endswith((".txt", ".csv", ".md")) or ctype.startswith("text/"):
        decoded = file_bytes.decode("utf-8", errors="replace").strip()
        if document_hint:
            decoded = f"{decoded}\n{document_hint.strip()}".strip()
        extracted_text = decoded or "Empty text document."
        engine_used = "plain_text_utf8"
        steps = ["utf8_text_decode"]
    else:
        extracted_text, engine_used, steps = _ocr_image_bytes(
            file_bytes, document_hint=document_hint
        )

    entities = extract_medical_entities(extracted_text)

    bundle = load_model_bundle("doc_classifier", model_dir=model_dir)
    clf = bundle["model"]
    classes: list[str] = [str(c) for c in bundle["classes"]]
    probs = clf.predict_proba([extracted_text])[0]

    scored = [
        DocumentClassScore(document_type=cls_name, confidence=round(float(prob), 4))
        for cls_name, prob in zip(classes, probs, strict=True)
    ]
    scored.sort(key=lambda x: x.confidence, reverse=True)
    top_class = scored[0]

    limitations = list(bundle["limitations"])
    if "fallback" in engine_used:
        limitations.append(
            "Native Tesseract OCR binary was not detected; image text relied on OpenCV/Pillow fallback."
        )

    return OCRExtractResponse(
        filename=filename or "uploaded_document",
        content_type=content_type or "application/octet-stream",
        ocr_engine_used=engine_used,
        preprocessing_applied=steps,
        extracted_text=extracted_text,
        predicted_document_type=top_class.document_type,
        classification_confidence=top_class.confidence,
        class_probabilities=scored,
        extracted_entities=entities,
        model_metrics=bundle["metrics"],
        limitations=limitations,
        safety=build_safety_disclaimer(
            "OCR extraction and document classification assist indexing only and require clinician verification."
        ),
    )

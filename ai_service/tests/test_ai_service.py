"""Comprehensive test suite for MediCore AI/ML & OCR microservice."""

from __future__ import annotations

import io
from pathlib import Path

import cv2
import numpy as np
import pymupdf
import pytesseract
from app.datasets.synthetic_generators import (
    DOCUMENT_CATEGORIES,
    generate_admission_dataset,
    generate_medical_document_corpus,
    generate_medicine_demand_dataset,
    generate_noshow_dataset,
    generate_resource_workload_dataset,
)
from app.main import app
from app.services.guardrails import CLINICAL_SAFETY_DISCLAIMER
from app.training.train_all import ensure_models_trained, models_exist, train_all_models
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw


def _assert_safety_guardrails(payload: dict) -> None:
    """Verify clinical safety disclaimer fields on every AI response."""
    assert "safety" in payload
    safety = payload["safety"]
    assert safety["is_decision_support_only"] is True
    assert safety["diagnoses_patients"] is False
    assert safety["prescribes_medications"] is False
    assert safety["human_review_required"] is True
    disclaimer_lower = safety["disclaimer"].lower()
    assert "does not diagnose" in disclaimer_lower
    assert "prescribe medications" in disclaimer_lower
    assert CLINICAL_SAFETY_DISCLAIMER in safety["disclaimer"]


def _build_synthetic_png_document() -> bytes:
    """Create a realistic medical document PNG using Pillow and OpenCV."""
    img = Image.new("RGB", (900, 420), color=(252, 252, 252))
    draw = ImageDraw.Draw(img)
    lines = [
        "CLINICAL PATHOLOGY LABORATORY REPORT",
        "Date: 2025-11-12 | Patient Name: Aarav Sharma | MRN: MRN-402918",
        "Hemoglobin: 13.4 g/dL | WBC Count: 7.2 x10^9/L",
        "Fasting Glucose: 104 mg/dL | HbA1c: 5.8 %",
    ]
    y = 40
    for line in lines:
        draw.text((35, y), line, fill=(20, 20, 20))
        y += 65

    # Convert through OpenCV to add light realistic scanner speckle noise
    bgr = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
    rng = np.random.default_rng(42)
    noise = rng.integers(-6, 7, size=bgr.shape, dtype=np.int16)
    noisy_bgr = np.clip(bgr.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    ok, encoded = cv2.imencode(".png", noisy_bgr)
    assert ok
    return encoded.tobytes()


def _build_pdf_document(lines: list[str]) -> bytes:
    """Create a PDF document via ReportLab when installed, else PyMuPDF."""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas

        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=letter)
        y = 740
        for line in lines:
            c.drawString(50, y, line)
            y -= 22
        c.showPage()
        c.save()
        return buf.getvalue()
    except ImportError:
        doc = pymupdf.open()
        page = doc.new_page()
        y = 60
        for line in lines:
            page.insert_text((50, y), line, fontsize=11)
            y += 22
        pdf_bytes = doc.tobytes()
        doc.close()
        return pdf_bytes


def test_synthetic_generators_shapes_and_reproducibility() -> None:
    """Synthetic generators are deterministic and return required columns."""
    adm_a = generate_admission_dataset(n_days=730, seed=42)
    adm_b = generate_admission_dataset(n_days=730, seed=42)
    assert adm_a.shape[0] == 730
    assert adm_a.equals(adm_b)
    for col in (
        "daily_admissions",
        "er_arrivals",
        "occupied_beds",
        "day_of_week",
        "month",
        "season_index",
        "flu_index",
        "holiday_flag",
        "avg_los",
        "bed_occupancy_pct",
    ):
        assert col in adm_a.columns

    noshow = generate_noshow_dataset(n_rows=3000, seed=42)
    assert noshow.shape[0] == 3000
    assert set(noshow["no_show"].unique()).issubset({0, 1})
    for col in (
        "lead_time_days",
        "age",
        "previous_noshows",
        "previous_visits",
        "distance_km",
        "sms_reminder_sent",
        "is_monday",
        "morning_slot",
        "rain_indicator",
        "insurance_active",
    ):
        assert col in noshow.columns

    med = generate_medicine_demand_dataset(n_rows=1800, seed=42)
    assert med.shape[0] == 1800
    assert "units_consumed" in med.columns

    docs = generate_medical_document_corpus(seed=42)
    assert len(docs) >= 300
    assert set(docs["document_type"].unique()) == set(DOCUMENT_CATEGORIES)

    workload = generate_resource_workload_dataset(n_rows=1000, seed=42)
    assert len(workload) == 1000
    assert "bottleneck_score" in workload.columns


def test_training_pipeline_and_accuracy_thresholds(tmp_path: Path) -> None:
    """Training pipeline creates 4 Joblib artifacts, registry JSON, and meets accuracy targets."""
    assert not models_exist(tmp_path)
    registry = ensure_models_trained(model_dir=tmp_path, seed=42)
    assert models_exist(tmp_path)
    assert (tmp_path / "model_registry.json").exists()

    models = registry["models"]
    assert set(models.keys()) == {
        "admission_forecaster",
        "noshow_classifier",
        "medicine_forecaster",
        "doc_classifier",
    }

    adm_metrics = models["admission_forecaster"]["metrics"]
    assert adm_metrics["r2"] >= 0.75
    assert adm_metrics["bed_occupancy_pct"]["r2"] >= 0.70

    noshow_metrics = models["noshow_classifier"]["metrics"]
    assert noshow_metrics["roc_auc"] >= 0.78
    assert noshow_metrics["accuracy"] >= 0.72

    med_metrics = models["medicine_forecaster"]["metrics"]
    assert med_metrics["r2"] >= 0.85

    doc_metrics = models["doc_classifier"]["metrics"]
    assert doc_metrics["accuracy"] >= 0.90
    assert doc_metrics["f1_macro"] >= 0.90

    # Retrain explicitly in tmp_path
    retrained = train_all_models(model_dir=tmp_path, seed=99)
    assert retrained["seed"] == 99


def test_health_models_train_and_secret_endpoints() -> None:
    """Health, model registry, train, and shared secret endpoints behave properly."""
    with TestClient(app) as client:
        resp = client.get("/api/v1/ai/health")
        assert resp.status_code == 200
        health = resp.json()
        assert health["status"] == "ok"
        assert health["models_loaded"] is True
        assert len(health["available_models"]) == 4
        _assert_safety_guardrails(health)

        models_resp = client.get("/api/v1/ai/models")
        assert models_resp.status_code == 200
        models_body = models_resp.json()
        assert "admission_forecaster" in models_body["models"]
        assert "limitations" in models_body["models"]["admission_forecaster"]
        _assert_safety_guardrails(models_body)

        bad_secret = client.get(
            "/api/v1/ai/models",
            headers={"X-AI-Service-Secret": "wrong-token"},
        )
        assert bad_secret.status_code == 401

        train_resp = client.post("/api/v1/ai/train", json={"force": False, "seed": 42})
        assert train_resp.status_code == 200
        assert train_resp.json()["status"] == "trained"


def test_admission_forecast_endpoint_flags_high_occupancy() -> None:
    """Admission forecast returns requested horizon and flags >85% occupancy alert days."""
    with TestClient(app) as client:
        resp = client.post(
            "/api/v1/ai/forecast/admissions",
            json={
                "horizon_days": 14,
                "total_beds": 200,
                "current_occupied_beds": 182,
                "start_date": "2026-01-10",
                "flu_index": 0.85,
                "avg_los": 5.2,
                "holiday_dates": ["2026-01-12"],
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["horizon_days"] == 14
        assert len(data["forecasts"]) == 14
        assert data["high_occupancy_threshold_pct"] == 85.0
        assert len(data["high_occupancy_alert_days"]) >= 1
        assert any(day["high_occupancy_alert"] for day in data["forecasts"])
        assert len(data["feature_importances"]) > 0
        assert len(data["limitations"]) > 0
        _assert_safety_guardrails(data)


def test_noshow_prediction_low_and_high_risk() -> None:
    """No-show predictor differentiates low-risk and high-risk profiles with interventions."""
    with TestClient(app) as client:
        low_resp = client.post(
            "/api/v1/ai/predict/noshow",
            json={
                "appointment_id": "apt-low",
                "lead_time_days": 1,
                "age": 62,
                "previous_noshows": 0,
                "previous_visits": 8,
                "distance_km": 2.5,
                "sms_reminder_sent": True,
                "is_monday": False,
                "morning_slot": True,
                "rain_indicator": False,
                "insurance_active": True,
            },
        )
        assert low_resp.status_code == 200
        low_data = low_resp.json()
        assert low_data["risk_tier"] == "LOW"
        assert low_data["no_show_probability"] < 0.30
        _assert_safety_guardrails(low_data)

        high_resp = client.post(
            "/api/v1/ai/predict/noshow",
            json={
                "appointment_id": "apt-high",
                "lead_time_days": 45,
                "age": 22,
                "previous_noshows": 4,
                "previous_visits": 1,
                "distance_km": 48.0,
                "sms_reminder_sent": False,
                "is_monday": True,
                "morning_slot": False,
                "rain_indicator": True,
                "insurance_active": False,
            },
        )
        assert high_resp.status_code == 200
        high_data = high_resp.json()
        assert high_data["risk_tier"] == "HIGH"
        assert high_data["no_show_probability"] >= 0.60
        assert len(high_data["top_contributing_factors"]) == 5
        assert len(high_data["recommended_interventions"]) >= 3
        _assert_safety_guardrails(high_data)


def test_medicine_forecast_endpoint_and_reorder_logic() -> None:
    """Medicine forecast predicts daily demand, stockout horizon, and reorder quantity."""
    with TestClient(app) as client:
        resp = client.post(
            "/api/v1/ai/forecast/medicine",
            json={
                "medicine_name": "Azithromycin 500mg",
                "medicine_category": "RESPIRATORY",
                "horizon_days": 14,
                "current_stock_units": 120,
                "daily_opd_volume": 280,
                "active_ipd_count": 160,
                "seasonal_respiratory_index": 0.85,
                "prev_7d_avg_dispensed": 72.0,
                "prev_30d_avg_dispensed": 65.0,
                "safety_stock_days": 7,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["forecasts"]) == 14
        assert data["total_predicted_demand"] > 120
        assert data["reorder_recommended"] is True
        assert data["suggested_reorder_quantity"] > 0
        assert data["days_until_stockout"] is not None
        assert data["days_until_stockout"] < 14
        _assert_safety_guardrails(data)


def test_ocr_extract_on_png_pdf_and_mocked_tesseract(monkeypatch) -> None:
    """OCR endpoint processes OpenCV PNG, PDF (ReportLab/PyMuPDF), and Tesseract OCR cleanly."""
    png_bytes = _build_synthetic_png_document()
    pdf_bytes = _build_pdf_document(
        [
            "OUTPATIENT PHARMACY PRESCRIPTION (Rx)",
            "Date: 2025-11-14 | Patient Name: Elena Rostova | MRN: MRN-884120",
            "Prescriber: Dr. Evelyn Carter",
            "Rx 1: Amoxicillin 500mg - Sig: 1 capsule every 8 hours for 7 days.",
            "Rx 2: Paracetamol 650mg - Sig: 1 tablet every 6 hours as needed for fever.",
            "Vitals: BP: 122/78 mmHg | HR: 76 bpm | SpO2: 98%",
        ]
    )

    with TestClient(app) as client:
        # 1. Generated Pillow/OpenCV PNG (runs OpenCV preprocessing + Tesseract or fallback)
        png_resp = client.post(
            "/api/v1/ai/ocr/extract",
            files={"file": ("lab_scan.png", png_bytes, "image/png")},
        )
        assert png_resp.status_code == 200
        png_data = png_resp.json()
        assert "opencv_grayscale" in png_data["preprocessing_applied"]
        assert "opencv_adaptive_threshold" in png_data["preprocessing_applied"]
        assert png_data["predicted_document_type"] in DOCUMENT_CATEGORIES
        assert abs(sum(c["confidence"] for c in png_data["class_probabilities"]) - 1.0) < 0.02
        _assert_safety_guardrails(png_data)

        # 2. Generated PDF (ReportLab / PyMuPDF) -> exact text extraction & entity parsing
        pdf_resp = client.post(
            "/api/v1/ai/ocr/extract",
            files={"file": ("prescription.pdf", pdf_bytes, "application/pdf")},
        )
        assert pdf_resp.status_code == 200
        pdf_data = pdf_resp.json()
        assert pdf_data["ocr_engine_used"] == "pymupdf_text"
        assert pdf_data["predicted_document_type"] == "PRESCRIPTION"
        assert pdf_data["classification_confidence"] >= 0.55
        entities = pdf_data["extracted_entities"]
        assert "Elena Rostova" in entities["patient_names"]
        assert "MRN-884120" in entities["mrns"]
        assert "2025-11-14" in entities["dates"]
        assert any("Amoxicillin" in m for m in entities["medications"])
        assert "blood_pressure" in entities["vitals"]
        _assert_safety_guardrails(pdf_data)

        # 3. Simulated native Tesseract binary available -> pytesseract+opencv path
        monkeypatch.setattr("app.services.ocr_intelligence.is_tesseract_available", lambda: True)
        monkeypatch.setattr(
            pytesseract,
            "image_to_string",
            lambda _img: (
                "CLINICAL PATHOLOGY LABORATORY REPORT\n"
                "Date: 2025-11-12 | Patient Name: Aarav Sharma | MRN: MRN-402918\n"
                "Hemoglobin: 13.4 g/dL | WBC Count: 7.2 x10^9/L | Fasting Glucose: 104 mg/dL"
            ),
        )
        tess_resp = client.post(
            "/api/v1/ai/ocr/extract",
            files={"file": ("lab_scan.png", png_bytes, "image/png")},
        )
        assert tess_resp.status_code == 200
        tess_data = tess_resp.json()
        assert tess_data["ocr_engine_used"] == "pytesseract+opencv"
        assert tess_data["predicted_document_type"] == "LAB_REPORT"
        assert "MRN-402918" in tess_data["extracted_entities"]["mrns"]
        assert len(tess_data["extracted_entities"]["lab_values"]) >= 2

        # 4. Empty upload returns 400
        empty_resp = client.post(
            "/api/v1/ai/ocr/extract",
            files={"file": ("empty.txt", b"", "text/plain")},
        )
        assert empty_resp.status_code == 400


def test_resource_optimizer_endpoint() -> None:
    """Resource optimizer computes bottleneck scores, nurse ratios, and bed reallocations."""
    with TestClient(app) as client:
        resp = client.post(
            "/api/v1/ai/optimize/resources",
            json={
                "hospital_name": "MediCore Central",
                "available_float_nurses": 5,
                "available_surge_beds": 6,
                "departments": [
                    {
                        "department_name": "Emergency",
                        "current_patients": 36,
                        "incoming_queue": 12,
                        "allocated_beds": 30,
                        "occupied_beds": 29,
                        "nurses_on_duty": 7,
                        "doctors_on_duty": 4,
                        "avg_wait_minutes": 72.0,
                        "acuity_level": "CRITICAL",
                    },
                    {
                        "department_name": "Orthopedics",
                        "current_patients": 8,
                        "incoming_queue": 1,
                        "allocated_beds": 24,
                        "occupied_beds": 8,
                        "nurses_on_duty": 4,
                        "doctors_on_duty": 2,
                        "avg_wait_minutes": 14.0,
                        "acuity_level": "LOW",
                    },
                ],
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["hospital_name"] == "MediCore Central"
        assert data["total_bottleneck_departments"] >= 1
        ed = next(d for d in data["department_analyses"] if d["department_name"] == "Emergency")
        assert ed["bottleneck_severity"] in ("HIGH", "CRITICAL")
        assert ed["nurse_delta"] > 0
        assert len(data["bed_reallocation_suggestions"]) >= 1
        _assert_safety_guardrails(data)

# MediCore – Local AI/ML & OCR Model Documentation

## 1. Design Principles
- **Zero External API Keys**: All models train and run 100% locally in `ai_service/` using Scikit-learn, Pandas, NumPy, OpenCV, Tesseract OCR / PyMuPDF / Pillow, and Joblib.
- **Synthetic Development Datasets**: Reproducible seeded generators in `ai_service/app/datasets/synthetic_generators.py` generate realistic healthcare operational data without exposing real PHI.
- **Clinical Safety Guardrails**: Every AI response embeds `guardrails.py` metadata explicitly affirming `is_decision_support_only: true`, `diagnoses_patients: false`, `prescribes_medications: false`, and `human_review_required: true`.

## 2. Implemented Models & Evaluation Metrics
| Model | Algorithm | Target | Metrics Reported |
| --- | --- | --- | --- |
| `admission_forecaster` | `GradientBoostingRegressor` | Daily hospital admissions & bed occupancy % | MAE, RMSE, R², Feature Importances |
| `noshow_classifier` | `RandomForestClassifier` | Appointment no-show probability & risk tier | Accuracy, Precision, Recall, F1, ROC-AUC, Feature Importances |
| `medicine_forecaster` | `RandomForestRegressor` | Daily medicine unit consumption & reorder suggestion | MAE, RMSE, R², Feature Importances |
| `doc_classifier` | `TfidfVectorizer + LogisticRegression` | Medical document category (`LAB_REPORT`, `PRESCRIPTION`, `DISCHARGE_SUMMARY`, `RADIOLOGY_REPORT`, `INSURANCE_CLAIM`) | Accuracy, Macro-F1, Per-class confidence |

## 3. OCR Document Intelligence Pipeline
1. Uploaded images (`.png`, `.jpg`, `.jpeg`) are decoded with OpenCV (`cv2.imdecode`), converted to grayscale, denoised (`fastNlMeansDenoising`), and adaptively thresholded.
2. Text extraction uses `pytesseract.image_to_string` when the `tesseract` binary is present on PATH; PDFs extract text via `pymupdf` (`fitz`) with raster fallback; when native `tesseract` is absent, a deterministic OpenCV/Pillow fallback extracts embedded/printable text and reports the exact `ocr_engine_used` field transparently.
3. Extracted text is parsed for structured entities (MRNs, dates, lab/vital numbers, common medications) and classified by `doc_classifier.joblib`.

## 4. Known Limitations
- Trained on synthetic distributions (`seed=42`); real hospital deployments require retraining on local historical data (`POST /api/v1/ai/train` or custom ETL) and continuous drift monitoring.
- Image OCR accuracy without native `tesseract-ocr` installed on the host OS is limited to PDF text layers, UTF-8 text files, or embedded metadata (Docker image `docker/ai.Dockerfile` includes `tesseract-ocr` preinstalled).

"""FastAPI entry point for MediCore standalone AI/ML & OCR microservice."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.schemas.ai_schemas import (
    AdmissionForecastRequest,
    AdmissionForecastResponse,
    FeatureImportanceItem,
    HealthResponse,
    MedicineForecastRequest,
    MedicineForecastResponse,
    ModelMetadata,
    ModelRegistryResponse,
    NoShowPredictionRequest,
    NoShowPredictionResponse,
    OCRExtractResponse,
    ResourceOptimizeRequest,
    ResourceOptimizeResponse,
    TrainRequest,
    TrainResponse,
)
from app.services.admission_forecast import forecast_admissions
from app.services.analytics_insights import (
    PharmacyAbcRequest,
    PharmacyAbcResponse,
    SurgeSimulationRequest,
    SurgeSimulationResponse,
    analyze_pharmacy_abc_ved,
    simulate_hospital_surge,
)
from app.services.guardrails import build_safety_disclaimer
from app.services.medicine_forecast import forecast_medicine_demand
from app.services.model_calibration import compute_model_diagnostics_report
from app.services.noshow_predictor import predict_noshow
from app.services.ocr_intelligence import is_tesseract_available, process_document_ocr
from app.services.resource_optimizer import optimize_hospital_resources
from app.training.train_all import (
    ensure_models_trained,
    load_registry,
    models_exist,
    train_all_models,
)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Ensure local Scikit-learn models are trained and available on startup."""
    ensure_models_trained()
    yield


def verify_shared_secret(
    x_ai_service_secret: Annotated[str | None, Header(alias="X-AI-Service-Secret")] = None,
) -> None:
    """Validate optional/configured internal service shared secret header."""
    settings = get_settings()
    if settings.REQUIRE_SHARED_SECRET and not x_ai_service_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-AI-Service-Secret header.",
        )
    if x_ai_service_secret is not None and x_ai_service_secret != settings.AI_SERVICE_SHARED_SECRET:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid X-AI-Service-Secret header.",
        )


def _registry_to_schema(raw: dict) -> ModelRegistryResponse:
    """Convert raw model_registry.json dict into Pydantic ModelRegistryResponse."""
    models_map: dict[str, ModelMetadata] = {}
    for key, meta in raw.get("models", {}).items():
        models_map[key] = ModelMetadata(
            model_key=meta["model_key"],
            model_name=meta["model_name"],
            task_type=meta["task_type"],
            algorithm=meta["algorithm"],
            artifact_path=meta["artifact_path"],
            dataset_rows=int(meta["dataset_rows"]),
            features=list(meta["features"]),
            metrics=dict(meta["metrics"]),
            feature_importances=[
                FeatureImportanceItem(**item) for item in meta.get("feature_importances", [])
            ],
            limitations=list(meta.get("limitations", [])),
            trained_at=str(meta.get("trained_at", raw.get("trained_at", ""))),
        )
    return ModelRegistryResponse(
        models=models_map,
        trained_at=str(raw.get("trained_at", "")),
        safety=build_safety_disclaimer(),
    )


settings = get_settings()
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "100% offline local AI/ML & OCR microservice for MediCore HMS. "
        "Decision-support estimates only; does not diagnose patients or prescribe medications."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/v1/ai/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    """Return service health, loaded local models, and OCR engine status."""
    registry = ensure_models_trained()
    return HealthResponse(
        status="ok",
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
        models_loaded=models_exist(),
        available_models=sorted(registry.get("models", {}).keys()),
        tesseract_available=is_tesseract_available(),
        safety=build_safety_disclaimer(),
    )


@app.get(
    "/api/v1/ai/models",
    response_model=ModelRegistryResponse,
    dependencies=[Depends(verify_shared_secret)],
    tags=["Models"],
)
async def get_models() -> ModelRegistryResponse:
    """Return model registry metadata, accuracy metrics, feature importances, and limitations."""
    raw = load_registry()
    return _registry_to_schema(raw)


@app.post(
    "/api/v1/ai/train",
    response_model=TrainResponse,
    dependencies=[Depends(verify_shared_secret)],
    tags=["Models"],
)
async def trigger_training(payload: TrainRequest | None = None) -> TrainResponse:
    """Train or retrain all 4 local Scikit-learn models on seeded synthetic datasets."""
    req = payload or TrainRequest()
    if req.force or not models_exist():
        raw = train_all_models(seed=req.seed)
    else:
        raw = load_registry()
    registry_schema = _registry_to_schema(raw)
    return TrainResponse(
        status="trained",
        trained_models=sorted(registry_schema.models.keys()),
        registry=registry_schema,
    )


@app.post(
    "/api/v1/ai/forecast/admissions",
    response_model=AdmissionForecastResponse,
    dependencies=[Depends(verify_shared_secret)],
    tags=["Forecasting"],
)
async def api_forecast_admissions(request: AdmissionForecastRequest) -> AdmissionForecastResponse:
    """Forecast hospital admissions and bed occupancy %, flagging >85% alert days."""
    return forecast_admissions(request)


@app.post(
    "/api/v1/ai/predict/noshow",
    response_model=NoShowPredictionResponse,
    dependencies=[Depends(verify_shared_secret)],
    tags=["Predictions"],
)
async def api_predict_noshow(request: NoShowPredictionRequest) -> NoShowPredictionResponse:
    """Predict appointment no-show probability, risk tier, drivers, and interventions."""
    return predict_noshow(request)


@app.post(
    "/api/v1/ai/forecast/medicine",
    response_model=MedicineForecastResponse,
    dependencies=[Depends(verify_shared_secret)],
    tags=["Forecasting"],
)
async def api_forecast_medicine(request: MedicineForecastRequest) -> MedicineForecastResponse:
    """Forecast medicine unit demand, days-until-stockout, and reorder quantity."""
    return forecast_medicine_demand(request)


@app.post(
    "/api/v1/ai/ocr/extract",
    response_model=OCRExtractResponse,
    dependencies=[Depends(verify_shared_secret)],
    tags=["OCR"],
)
async def api_ocr_extract(
    file: Annotated[UploadFile, File(...)],
    document_hint: Annotated[str | None, Form()] = None,
) -> OCRExtractResponse:
    """Run OpenCV preprocessing, OCR/PDF extraction, regex entity extraction, and doc classification."""
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    return process_document_ocr(
        file_bytes=file_bytes,
        filename=file.filename or "uploaded_document",
        content_type=file.content_type,
        document_hint=document_hint,
    )


@app.post(
    "/api/v1/ai/optimize/resources",
    response_model=ResourceOptimizeResponse,
    dependencies=[Depends(verify_shared_secret)],
    tags=["Optimization"],
)
async def api_optimize_resources(request: ResourceOptimizeRequest) -> ResourceOptimizeResponse:
    """Compute department workload bottlenecks, nurse ratios, and bed reallocation suggestions."""
    return optimize_hospital_resources(request)


@app.post(
    "/api/v1/ai/analytics/surge-simulator",
    response_model=SurgeSimulationResponse,
    dependencies=[Depends(verify_shared_secret)],
    tags=["Optimization"],
)
async def api_surge_simulator(request: SurgeSimulationRequest) -> SurgeSimulationResponse:
    """Simulate hospital bed capacity and nurse staffing under surge scenarios."""
    return simulate_hospital_surge(request)


@app.post(
    "/api/v1/ai/analytics/pharmacy-abc",
    response_model=PharmacyAbcResponse,
    dependencies=[Depends(verify_shared_secret)],
    tags=["Optimization"],
)
async def api_pharmacy_abc(request: PharmacyAbcRequest) -> PharmacyAbcResponse:
    """Run ABC/VED spend segmentation and stockout risk scoring."""
    return analyze_pharmacy_abc_ved(request)


@app.get(
    "/api/v1/ai/models/diagnostics",
    dependencies=[Depends(verify_shared_secret)],
    tags=["Models"],
)
async def api_model_diagnostics():
    """Run local offline held-out evaluation & calibration diagnostics across trained ML models."""
    return compute_model_diagnostics_report()

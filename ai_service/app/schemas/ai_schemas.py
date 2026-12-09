"""Pydantic v2 request and response schemas for all MediCore AI endpoints."""

from __future__ import annotations

from datetime import date as dt_date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class SafetyDisclaimer(BaseModel):
    """Explicit clinical AI safety disclaimer attached to every response."""

    model_config = ConfigDict(frozen=True)

    disclaimer: str
    is_decision_support_only: bool = True
    diagnoses_patients: bool = False
    prescribes_medications: bool = False
    human_review_required: bool = True


class FeatureImportanceItem(BaseModel):
    """Feature importance score from a trained Scikit-learn model."""

    feature: str
    importance: float


class ModelMetadata(BaseModel):
    """Metadata, evaluation metrics, feature importances, and limitations for a model."""

    model_key: str
    model_name: str
    task_type: str
    algorithm: str
    artifact_path: str
    dataset_rows: int
    features: list[str]
    metrics: dict[str, Any]
    feature_importances: list[FeatureImportanceItem]
    limitations: list[str]
    trained_at: str


class HealthResponse(BaseModel):
    """Health check response for the AI microservice."""

    status: str
    service: str
    version: str
    models_loaded: bool
    available_models: list[str]
    tesseract_available: bool
    safety: SafetyDisclaimer


class ModelRegistryResponse(BaseModel):
    """Full local model registry metadata response."""

    models: dict[str, ModelMetadata]
    trained_at: str
    safety: SafetyDisclaimer


class TrainRequest(BaseModel):
    """Optional configuration to trigger local model retraining."""

    force: bool = True
    seed: int = Field(default=42, ge=0, le=1_000_000)


class TrainResponse(BaseModel):
    """Response returned after local model training completes."""

    status: str
    trained_models: list[str]
    registry: ModelRegistryResponse


# ---------------------------------------------------------------------------
# Admission & Bed Occupancy Forecasting
# ---------------------------------------------------------------------------
class AdmissionForecastRequest(BaseModel):
    """Input parameters for 7-30 day hospital admission and bed occupancy forecast."""

    horizon_days: int = Field(default=14, ge=1, le=30)
    total_beds: int = Field(default=200, ge=10, le=5000)
    current_occupied_beds: int = Field(default=145, ge=0, le=5000)
    start_date: dt_date | None = None
    flu_index: float = Field(default=0.35, ge=0.0, le=1.0)
    avg_los: float = Field(default=4.2, ge=1.0, le=30.0)
    holiday_dates: list[dt_date] = Field(default_factory=list)
    hospital_id: str | None = None


class DailyAdmissionForecast(BaseModel):
    """Single day admission and bed occupancy forecast point."""

    date: str
    day_of_week: int
    predicted_admissions: int
    predicted_er_arrivals: int
    predicted_occupied_beds: int
    predicted_bed_occupancy_pct: float
    high_occupancy_alert: bool
    alert_level: Literal["NORMAL", "ELEVATED", "CRITICAL"]


class AdmissionForecastResponse(BaseModel):
    """Multi-day admission and bed occupancy forecast response."""

    horizon_days: int
    total_beds: int
    high_occupancy_threshold_pct: float
    high_occupancy_alert_days: list[str]
    peak_occupancy_pct: float
    avg_predicted_admissions: float
    forecasts: list[DailyAdmissionForecast]
    model_metrics: dict[str, Any]
    feature_importances: list[FeatureImportanceItem]
    limitations: list[str]
    safety: SafetyDisclaimer


# ---------------------------------------------------------------------------
# Appointment No-Show Risk Prediction
# ---------------------------------------------------------------------------
class NoShowPredictionRequest(BaseModel):
    """Appointment and patient operational features for no-show prediction."""

    lead_time_days: int = Field(default=7, ge=0, le=365)
    age: int = Field(default=38, ge=0, le=120)
    previous_noshows: int = Field(default=0, ge=0, le=100)
    previous_visits: int = Field(default=3, ge=0, le=500)
    distance_km: float = Field(default=8.5, ge=0.0, le=500.0)
    sms_reminder_sent: bool = True
    is_monday: bool = False
    morning_slot: bool = True
    rain_indicator: bool = False
    insurance_active: bool = True
    appointment_id: str | None = None


class ContributingFactor(BaseModel):
    """Top feature contributing to the no-show prediction."""

    factor: str
    impact: Literal["INCREASES_RISK", "DECREASES_RISK", "NEUTRAL"]
    importance: float
    value: Any


class NoShowPredictionResponse(BaseModel):
    """Predicted no-show probability, risk tier, drivers, and interventions."""

    appointment_id: str | None = None
    no_show_probability: float
    risk_tier: Literal["LOW", "MEDIUM", "HIGH"]
    top_contributing_factors: list[ContributingFactor]
    recommended_interventions: list[str]
    model_metrics: dict[str, Any]
    feature_importances: list[FeatureImportanceItem]
    limitations: list[str]
    safety: SafetyDisclaimer


# ---------------------------------------------------------------------------
# Medicine Demand & Stockout Forecasting
# ---------------------------------------------------------------------------
MedicineCategory = Literal[
    "ANTIBIOTIC",
    "ANALGESIC",
    "RESPIRATORY",
    "CARDIOVASCULAR",
    "ANTIDIABETIC",
    "IV_FLUID",
]


class MedicineForecastRequest(BaseModel):
    """Input parameters for 7-30 day pharmacy medicine consumption forecast."""

    medicine_name: str = Field(default="Amoxicillin 500mg", min_length=1, max_length=120)
    medicine_category: MedicineCategory = "ANTIBIOTIC"
    horizon_days: int = Field(default=14, ge=1, le=30)
    current_stock_units: int = Field(default=450, ge=0, le=1_000_000)
    daily_opd_volume: int = Field(default=220, ge=0, le=10_000)
    active_ipd_count: int = Field(default=140, ge=0, le=5_000)
    seasonal_respiratory_index: float = Field(default=0.4, ge=0.0, le=1.0)
    prev_7d_avg_dispensed: float = Field(default=42.0, ge=0.0, le=50_000.0)
    prev_30d_avg_dispensed: float = Field(default=38.0, ge=0.0, le=50_000.0)
    safety_stock_days: int = Field(default=7, ge=1, le=60)
    start_date: dt_date | None = None


class DailyMedicineForecast(BaseModel):
    """Single day medicine demand forecast point."""

    date: str
    day_of_week: int
    predicted_units: float
    projected_remaining_stock: float


class MedicineForecastResponse(BaseModel):
    """Multi-day medicine consumption, stockout estimate, and reorder recommendation."""

    medicine_name: str
    medicine_category: str
    horizon_days: int
    current_stock_units: int
    total_predicted_demand: float
    avg_daily_demand: float
    days_until_stockout: float | None
    reorder_recommended: bool
    suggested_reorder_quantity: int
    forecasts: list[DailyMedicineForecast]
    model_metrics: dict[str, Any]
    feature_importances: list[FeatureImportanceItem]
    limitations: list[str]
    safety: SafetyDisclaimer


# ---------------------------------------------------------------------------
# OCR Document Intelligence
# ---------------------------------------------------------------------------
class DocumentClassScore(BaseModel):
    """Probability score for a medical document category."""

    document_type: str
    confidence: float


class ExtractedEntities(BaseModel):
    """Structured clinical/administrative entities parsed via regex."""

    patient_names: list[str]
    mrns: list[str]
    dates: list[str]
    vitals: dict[str, str]
    lab_values: list[dict[str, str]]
    medications: list[str]
    amounts: list[str]


class OCRExtractResponse(BaseModel):
    """OCR extraction, OpenCV preprocessing summary, entities, and document classification."""

    filename: str
    content_type: str
    ocr_engine_used: str
    preprocessing_applied: list[str]
    extracted_text: str
    predicted_document_type: str
    classification_confidence: float
    class_probabilities: list[DocumentClassScore]
    extracted_entities: ExtractedEntities
    model_metrics: dict[str, Any]
    limitations: list[str]
    safety: SafetyDisclaimer


# ---------------------------------------------------------------------------
# Resource & Patient Flow Optimization
# ---------------------------------------------------------------------------
class DepartmentInput(BaseModel):
    """Current snapshot of a hospital department for workload optimization."""

    department_name: str = Field(..., min_length=1, max_length=80)
    current_patients: int = Field(..., ge=0, le=2000)
    incoming_queue: int = Field(default=0, ge=0, le=1000)
    allocated_beds: int = Field(default=20, ge=0, le=1000)
    occupied_beds: int = Field(default=15, ge=0, le=1000)
    nurses_on_duty: int = Field(default=4, ge=0, le=500)
    doctors_on_duty: int = Field(default=2, ge=0, le=200)
    avg_wait_minutes: float = Field(default=20.0, ge=0.0, le=1440.0)
    acuity_level: Literal["LOW", "MODERATE", "HIGH", "CRITICAL"] = "MODERATE"


class ResourceOptimizeRequest(BaseModel):
    """Hospital resource optimization input payload."""

    hospital_name: str = "MediCore General Hospital"
    departments: list[DepartmentInput] = Field(default_factory=list)
    available_float_nurses: int = Field(default=4, ge=0, le=100)
    available_surge_beds: int = Field(default=10, ge=0, le=500)


class DepartmentWorkloadAnalysis(BaseModel):
    """Department-level bottleneck score and staffing/bed recommendation."""

    department_name: str
    bed_utilization_pct: float
    current_nurse_to_patient_ratio: str
    recommended_nurse_to_patient_ratio: str
    recommended_nurses: int
    nurse_delta: int
    recommended_beds: int
    bed_delta: int
    bottleneck_score: float
    bottleneck_severity: Literal["LOW", "MODERATE", "HIGH", "CRITICAL"]
    action_items: list[str]


class BedReallocationSuggestion(BaseModel):
    """Actionable bed reallocation recommendation between units or surge pool."""

    from_source: str
    to_department: str
    beds_to_reallocate: int
    reason: str


class ResourceOptimizeResponse(BaseModel):
    """Hospital-wide workload analytics, bottleneck scores, and optimization plan."""

    hospital_name: str
    overall_flow_efficiency_score: float
    total_bottleneck_departments: int
    department_analyses: list[DepartmentWorkloadAnalysis]
    bed_reallocation_suggestions: list[BedReallocationSuggestion]
    staffing_summary: dict[str, Any]
    benchmark_summary: dict[str, Any]
    limitations: list[str]
    safety: SafetyDisclaimer

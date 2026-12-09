// ---------------------------------------------------------------------------
// MediCore Standalone FastAPI AI/ML & OCR Microservice Schemas
// ---------------------------------------------------------------------------

export interface SafetyDisclaimer {
  disclaimer: string;
  is_decision_support_only: boolean;
  diagnoses_patients: boolean;
  prescribes_medications: boolean;
  human_review_required: boolean;
}

export interface FeatureImportanceItem {
  feature: string;
  importance: number;
}

export interface ModelMetadata {
  model_key: string;
  model_name: string;
  task_type: string;
  algorithm: string;
  artifact_path: string;
  dataset_rows: number;
  features: string[];
  metrics: Record<string, unknown>;
  feature_importances: FeatureImportanceItem[];
  limitations: string[];
  trained_at: string;
}

export interface AIHealthResponse {
  status: string;
  service: string;
  version: string;
  models_loaded: boolean;
  available_models: string[];
  tesseract_available: boolean;
  safety: SafetyDisclaimer;
}

export interface ModelRegistryResponse {
  models: Record<string, ModelMetadata>;
  trained_at: string;
  safety: SafetyDisclaimer;
}

export interface TrainRequest {
  force?: boolean;
  seed?: number;
}

export interface TrainResponse {
  status: string;
  trained_models: string[];
  registry: ModelRegistryResponse;
}

// ---------------------------------------------------------------------------
// Admission & Bed Occupancy Forecasting
// ---------------------------------------------------------------------------

export interface AdmissionForecastRequest {
  horizon_days?: number;
  total_beds?: number;
  current_occupied_beds?: number;
  start_date?: string | null;
  flu_index?: number;
  avg_los?: number;
  holiday_dates?: string[];
  hospital_id?: string | null;
}

export interface DailyAdmissionForecast {
  date: string;
  day_of_week: number;
  predicted_admissions: number;
  predicted_er_arrivals: number;
  predicted_occupied_beds: number;
  predicted_bed_occupancy_pct: number;
  high_occupancy_alert: boolean;
  alert_level: "NORMAL" | "ELEVATED" | "CRITICAL";
}

export interface AdmissionForecastResponse {
  horizon_days: number;
  total_beds: number;
  high_occupancy_threshold_pct: number;
  high_occupancy_alert_days: string[];
  peak_occupancy_pct: number;
  avg_predicted_admissions: number;
  forecasts: DailyAdmissionForecast[];
  model_metrics: Record<string, unknown>;
  feature_importances: FeatureImportanceItem[];
  limitations: string[];
  safety: SafetyDisclaimer;
}

// ---------------------------------------------------------------------------
// Appointment No-Show Risk Prediction
// ---------------------------------------------------------------------------

export interface NoShowPredictionRequest {
  lead_time_days?: number;
  age?: number;
  previous_noshows?: number;
  previous_visits?: number;
  distance_km?: number;
  sms_reminder_sent?: boolean;
  is_monday?: boolean;
  morning_slot?: boolean;
  rain_indicator?: boolean;
  insurance_active?: boolean;
  appointment_id?: string | null;
}

export interface ContributingFactor {
  factor: string;
  impact: "INCREASES_RISK" | "DECREASES_RISK" | "NEUTRAL";
  importance: number;
  value: unknown;
}

export interface NoShowPredictionResponse {
  appointment_id?: string | null;
  no_show_probability: number;
  risk_tier: "LOW" | "MEDIUM" | "HIGH";
  top_contributing_factors: ContributingFactor[];
  recommended_interventions: string[];
  model_metrics: Record<string, unknown>;
  feature_importances: FeatureImportanceItem[];
  limitations: string[];
  safety: SafetyDisclaimer;
}

// ---------------------------------------------------------------------------
// Medicine Demand & Stockout Forecasting
// ---------------------------------------------------------------------------

export type MedicineCategory =
  | "ANTIBIOTIC"
  | "ANALGESIC"
  | "RESPIRATORY"
  | "CARDIOVASCULAR"
  | "ANTIDIABETIC"
  | "IV_FLUID";

export interface MedicineForecastRequest {
  medicine_name?: string;
  medicine_category?: MedicineCategory;
  horizon_days?: number;
  current_stock_units?: number;
  daily_opd_volume?: number;
  active_ipd_count?: number;
  seasonal_respiratory_index?: number;
  prev_7d_avg_dispensed?: number;
  prev_30d_avg_dispensed?: number;
  safety_stock_days?: number;
  start_date?: string | null;
}

export interface DailyMedicineForecast {
  date: string;
  day_of_week: number;
  predicted_units: number;
  projected_remaining_stock: number;
}

export interface MedicineForecastResponse {
  medicine_name: string;
  medicine_category: string;
  horizon_days: number;
  current_stock_units: number;
  total_predicted_demand: number;
  avg_daily_demand: number;
  days_until_stockout: number | null;
  reorder_recommended: boolean;
  suggested_reorder_quantity: number;
  forecasts: DailyMedicineForecast[];
  model_metrics: Record<string, unknown>;
  feature_importances: FeatureImportanceItem[];
  limitations: string[];
  safety: SafetyDisclaimer;
}

// ---------------------------------------------------------------------------
// OCR Document Intelligence
// ---------------------------------------------------------------------------

export interface DocumentClassScore {
  document_type: string;
  confidence: number;
}

export interface ExtractedEntities {
  patient_names: string[];
  mrns: string[];
  dates: string[];
  vitals: Record<string, string>;
  lab_values: Array<Record<string, string>>;
  medications: string[];
  amounts: string[];
}

export interface OCRExtractResponse {
  filename: string;
  content_type: string;
  ocr_engine_used: string;
  preprocessing_applied: string[];
  extracted_text: string;
  predicted_document_type: string;
  classification_confidence: number;
  class_probabilities: DocumentClassScore[];
  extracted_entities: ExtractedEntities;
  model_metrics: Record<string, unknown>;
  limitations: string[];
  safety: SafetyDisclaimer;
}

// ---------------------------------------------------------------------------
// Resource & Patient Flow Optimization
// ---------------------------------------------------------------------------

export interface DepartmentWorkloadInput {
  department_name: string;
  current_patients: number;
  incoming_queue?: number;
  allocated_beds?: number;
  occupied_beds?: number;
  nurses_on_duty?: number;
  doctors_on_duty?: number;
  avg_wait_minutes?: number;
  acuity_level?: "LOW" | "MODERATE" | "HIGH" | "CRITICAL";
}

export interface ResourceOptimizeRequest {
  hospital_name?: string;
  departments: DepartmentWorkloadInput[];
  available_float_nurses?: number;
  available_surge_beds?: number;
}

export interface DepartmentWorkloadAnalysis {
  department_name: string;
  bed_utilization_pct: number;
  current_nurse_to_patient_ratio: string;
  recommended_nurse_to_patient_ratio: string;
  recommended_nurses: number;
  nurse_delta: number;
  recommended_beds: number;
  bed_delta: number;
  bottleneck_score: number;
  bottleneck_severity: "LOW" | "MODERATE" | "HIGH" | "CRITICAL";
  action_items: string[];
}

export interface BedReallocationSuggestion {
  from_source: string;
  to_department: string;
  beds_to_reallocate: number;
  reason: string;
}

export interface ResourceOptimizeResponse {
  hospital_name: string;
  overall_flow_efficiency_score: number;
  total_bottleneck_departments: number;
  department_analyses: DepartmentWorkloadAnalysis[];
  bed_reallocation_suggestions: BedReallocationSuggestion[];
  staffing_summary: Record<string, unknown>;
  benchmark_summary: Record<string, unknown>;
  limitations: string[];
  safety: SafetyDisclaimer;
}

// ---------------------------------------------------------------------------
// Django Analytics AI Proxy
// ---------------------------------------------------------------------------

export interface AIProxyRequest {
  endpoint: string;
  payload?: Record<string, unknown>;
  hospital?: string | null;
}

export interface AIProxyStatusResponse {
  status: "online" | "offline";
  health?: AIHealthResponse;
  models?: ModelRegistryResponse | Record<string, unknown>;
  error?: boolean;
  detail?: string;
}

export interface AIProxyInvokeResponse<T = Record<string, unknown>> {
  forecast_run_id: string | null;
  model_name: string;
  endpoint: string;
  result: T;
}

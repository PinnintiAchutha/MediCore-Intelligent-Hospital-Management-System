export type Gender = "MALE" | "FEMALE" | "OTHER" | string;
export type BloodGroup = "A+" | "A-" | "B+" | "B-" | "AB+" | "AB-" | "O+" | "O-" | "UNKNOWN" | string;

export interface Patient {
  id: string;
  hospital: string;
  hospital_name?: string;
  mrn: string;
  user: string | null;
  first_name: string;
  last_name: string;
  full_name: string;
  date_of_birth: string;
  age: number;
  gender: Gender;
  blood_group: BloodGroup;
  phone: string;
  email: string;
  address: string;
  city: string;
  emergency_contact_name: string;
  emergency_contact_phone: string;
  masked_national_id: string;
  insurance_member_id: string;
  marital_status: string;
  occupation: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PatientCreatePayload {
  mrn?: string;
  user?: string | null;
  first_name: string;
  last_name: string;
  date_of_birth: string;
  gender: Gender;
  blood_group?: BloodGroup;
  phone: string;
  email?: string;
  address?: string;
  city?: string;
  emergency_contact_name?: string;
  emergency_contact_phone?: string;
  national_id?: string;
  insurance_member_id?: string;
  marital_status?: string;
  occupation?: string;
}

export type PatientUpdatePayload = Partial<PatientCreatePayload> & {
  is_active?: boolean;
};

export interface PatientDocument {
  id: string;
  hospital: string;
  patient: string;
  patient_name?: string;
  patient_mrn?: string;
  document_type: string;
  title: string;
  file: string;
  ocr_extracted_text: string;
  ai_classified_category: string;
  uploaded_by: string | null;
  uploaded_by_name?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PatientPortalAppointment {
  id: string;
  appointment_number: string;
  status: string;
  date: string | null;
  start_time: string | null;
  doctor_name: string;
  department_name: string;
  reason: string;
}

export interface PatientPortalPrescription {
  id: string;
  prescription_number: string;
  status: string;
  prescribed_at: string | null;
  doctor_name: string;
  notes: string;
}

export interface PatientPortalLabOrder {
  id: string;
  order_number: string;
  status: string;
  priority: string;
  test_name: string;
  ordered_at: string;
}

export interface PatientPortalSummary {
  patient: Patient;
  upcoming_appointments: PatientPortalAppointment[];
  recent_vitals: VitalSign[];
  active_prescriptions: PatientPortalPrescription[];
  lab_orders: PatientPortalLabOrder[];
  unpaid_invoices_count: number;
}

// ---------------------------------------------------------------------------
// EMR
// ---------------------------------------------------------------------------

export interface MedicalRecord {
  id: string;
  hospital: string;
  patient: string;
  patient_name?: string;
  patient_mrn?: string;
  record_number: string;
  primary_complaint: string;
  summary: string;
  past_medical_history: string;
  family_history: string;
  social_history: string;
  created_by: string | null;
  created_by_name?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface MedicalRecordCreatePayload {
  patient: string;
  primary_complaint: string;
  summary?: string;
  past_medical_history?: string;
  family_history?: string;
  social_history?: string;
}

export interface VitalSign {
  id: string;
  hospital: string;
  patient: string;
  patient_name?: string;
  patient_mrn?: string;
  recorded_by: string | null;
  recorded_by_name?: string;
  temperature_c: string | number | null;
  heart_rate_bpm: number | null;
  systolic_bp: number | null;
  diastolic_bp: number | null;
  respiratory_rate: number | null;
  spo2_pct: string | number | null;
  weight_kg: string | number | null;
  height_cm: string | number | null;
  bmi: string | number | null;
  pain_score: number | null;
  recorded_at: string;
  is_abnormal: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface VitalSignCreatePayload {
  patient: string;
  temperature_c?: string | number | null;
  heart_rate_bpm?: number | null;
  systolic_bp?: number | null;
  diastolic_bp?: number | null;
  respiratory_rate?: number | null;
  spo2_pct?: string | number | null;
  weight_kg?: string | number | null;
  height_cm?: string | number | null;
  pain_score?: number | null;
  recorded_at?: string;
}

export interface Allergy {
  id: string;
  hospital: string;
  patient: string;
  patient_name?: string;
  patient_mrn?: string;
  allergen: string;
  allergy_type: string;
  reaction: string;
  severity: "MILD" | "MODERATE" | "SEVERE" | "LIFE_THREATENING" | string;
  verified_by: string | null;
  verified_by_name?: string;
  onset_date: string | null;
  status: "ACTIVE" | "INACTIVE" | "RESOLVED" | string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface AllergyCreatePayload {
  patient: string;
  allergen: string;
  allergy_type: string;
  reaction?: string;
  severity: string;
  onset_date?: string | null;
  status?: string;
}

export interface Diagnosis {
  id: string;
  hospital: string;
  patient: string;
  patient_name?: string;
  patient_mrn?: string;
  doctor: string | null;
  doctor_name?: string;
  icd10_code: string;
  description: string;
  diagnosis_type: "PRIMARY" | "SECONDARY" | "PROVISIONAL" | "DIFFERENTIAL" | string;
  status: "ACTIVE" | "RESOLVED" | "CHRONIC" | "RULED_OUT" | string;
  diagnosed_at: string;
  notes: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface DiagnosisCreatePayload {
  patient: string;
  doctor?: string | null;
  icd10_code?: string;
  description: string;
  diagnosis_type?: string;
  status?: string;
  diagnosed_at?: string;
  notes?: string;
}

export interface ClinicalNote {
  id: string;
  hospital: string;
  patient: string;
  patient_name?: string;
  patient_mrn?: string;
  author: string | null;
  author_name?: string;
  note_type: "SOAP" | "PROGRESS" | "CONSULTATION" | "DISCHARGE" | "NURSING" | string;
  subjective: string;
  objective: string;
  assessment: string;
  plan: string;
  encounter_ref: string;
  is_signed: boolean;
  signed_at: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ClinicalNoteCreatePayload {
  patient: string;
  note_type: string;
  subjective?: string;
  objective?: string;
  assessment?: string;
  plan?: string;
  encounter_ref?: string;
}

export interface PatientTimelineEvent {
  type: string;
  id: string;
  timestamp: string;
  title: string;
  details: Record<string, unknown>;
}

export interface PatientTimelineResponse {
  patient: {
    id: string;
    mrn: string;
    full_name: string;
    gender: string;
    blood_group: string;
    date_of_birth: string | null;
  };
  medical_record: MedicalRecord | null;
  vitals: VitalSign[];
  allergies: Allergy[];
  diagnoses: Diagnosis[];
  clinical_notes: ClinicalNote[];
  events: PatientTimelineEvent[];
}

// ---------------------------------------------------------------------------
// Doctors & Schedules
// ---------------------------------------------------------------------------

export interface DoctorSchedule {
  id: string;
  hospital: string;
  doctor: string;
  doctor_name?: string;
  day_of_week: number;
  day_name?: string;
  start_time: string;
  end_time: string;
  slot_duration_minutes: number;
  room_number: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface DoctorScheduleCreatePayload {
  doctor: string;
  day_of_week: number;
  start_time: string;
  end_time: string;
  slot_duration_minutes?: number;
  room_number?: string;
}

export interface Doctor {
  id: string;
  hospital: string;
  hospital_name?: string;
  user: string;
  full_name: string;
  email: string;
  phone: string;
  department: string;
  department_name?: string;
  license_number: string;
  specialization: string;
  qualification: string;
  consultation_fee: string | number;
  experience_years: number;
  availability_status: "AVAILABLE" | "BUSY" | "ON_LEAVE" | "OFFLINE" | string;
  max_daily_appointments: number;
  bio: string;
  schedules: DoctorSchedule[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface DoctorCreatePayload {
  user: string;
  department: string;
  license_number: string;
  specialization: string;
  qualification: string;
  consultation_fee: string | number;
  experience_years?: number;
  availability_status?: string;
  max_daily_appointments?: number;
  bio?: string;
}

export interface DoctorPortalSummary {
  doctor: Doctor;
  date: string;
  appointments_today: {
    total: number;
    scheduled: number;
    checked_in: number;
    in_progress: number;
    completed: number;
  };
  opd_queue_count: number;
  active_ipd_patients: number;
  active_emergency_cases: number;
  schedules_today: DoctorSchedule[];
}

// ---------------------------------------------------------------------------
// Appointments & Queues
// ---------------------------------------------------------------------------

export type AppointmentStatus =
  | "SCHEDULED"
  | "CHECKED_IN"
  | "IN_PROGRESS"
  | "COMPLETED"
  | "CANCELLED"
  | "NO_SHOW"
  | string;

export interface AppointmentQueue {
  id: string;
  hospital: string;
  appointment: string;
  appointment_number?: string;
  patient_id?: string;
  doctor_id?: string;
  token_number: number;
  queue_status: "WAITING" | "CALLED" | "IN_CONSULTATION" | "DONE" | "SKIPPED" | string;
  priority_score: number;
  called_at: string | null;
  completed_at: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Appointment {
  id: string;
  hospital: string;
  appointment_number: string;
  patient: string;
  patient_name: string;
  doctor: string;
  doctor_name: string;
  department: string | null;
  department_name?: string;
  scheduled_date: string;
  scheduled_time: string;
  duration_minutes: number;
  visit_type: "NEW" | "FOLLOW_UP" | "TELEHEALTH" | "WALK_IN" | string;
  status: AppointmentStatus;
  reason: string;
  noshow_risk_score: string | number | null;
  checked_in_at: string | null;
  cancelled_reason: string;
  queue_entry: AppointmentQueue | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface AppointmentCreatePayload {
  patient: string;
  doctor: string;
  department?: string | null;
  scheduled_date: string;
  scheduled_time: string;
  duration_minutes?: number;
  visit_type?: string;
  reason?: string;
}

// ---------------------------------------------------------------------------
// OPD & IPD
// ---------------------------------------------------------------------------

export interface OPDVisit {
  id: string;
  hospital: string;
  visit_number: string;
  patient: string;
  patient_name: string;
  doctor: string;
  doctor_name: string;
  department: string | null;
  department_name?: string;
  appointment: string | null;
  appointment_number?: string | null;
  chief_complaint: string;
  symptoms: string;
  clinical_findings: string;
  treatment_plan: string;
  follow_up_date: string | null;
  status: "REGISTERED" | "WAITING" | "IN_CONSULTATION" | "COMPLETED" | "CANCELLED" | string;
  consultation_started_at: string | null;
  consultation_ended_at: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface OPDVisitCreatePayload {
  patient: string;
  doctor: string;
  department?: string | null;
  appointment?: string | null;
  chief_complaint: string;
  symptoms?: string;
  clinical_findings?: string;
  treatment_plan?: string;
  follow_up_date?: string | null;
}

export interface CompleteOPDConsultationPayload {
  clinical_findings?: string;
  treatment_plan?: string;
  follow_up_date?: string | null;
  symptoms?: string;
}

export interface IPDRoundNote {
  id: string;
  hospital: string;
  admission: string;
  admission_number?: string;
  doctor: string;
  doctor_name?: string;
  round_datetime: string;
  clinical_status: string;
  observations: string;
  orders_summary: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface IPDRoundNoteCreatePayload {
  admission: string;
  doctor: string;
  round_datetime?: string;
  clinical_status: string;
  observations: string;
  orders_summary?: string;
}

export interface IPDAdmission {
  id: string;
  hospital: string;
  admission_number: string;
  patient: string;
  patient_name: string;
  attending_doctor: string;
  attending_doctor_name: string;
  department: string | null;
  department_name?: string;
  ward: string | null;
  ward_name: string | null;
  bed: string | null;
  bed_label: string | null;
  admission_type: "ELECTIVE" | "EMERGENCY" | "TRANSFER" | string;
  admission_reason: string;
  admitted_at: string;
  expected_discharge_at: string | null;
  actual_discharge_at: string | null;
  status: "ADMITTED" | "IN_TREATMENT" | "DISCHARGE_PENDING" | "DISCHARGED" | string;
  round_notes: IPDRoundNote[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface IPDAdmissionCreatePayload {
  patient: string;
  attending_doctor: string;
  department?: string | null;
  ward?: string | null;
  bed?: string | null;
  admission_type: string;
  admission_reason: string;
  admitted_at?: string;
  expected_discharge_at?: string | null;
}

export interface DischargeSummary {
  id: string;
  hospital: string;
  admission: string;
  admission_number?: string;
  patient: string;
  patient_name: string;
  prepared_by: string | null;
  prepared_by_name: string;
  discharge_disposition: "HOME" | "TRANSFER" | "AMA" | "EXPIRED" | string;
  final_diagnosis: string;
  hospital_course: string;
  discharge_medications_summary: string;
  follow_up_instructions: string;
  discharge_datetime: string | null;
  is_finalized: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface DischargeSummaryCreatePayload {
  admission: string;
  patient?: string;
  prepared_by?: string;
  discharge_disposition: string;
  final_diagnosis: string;
  hospital_course: string;
  discharge_medications_summary?: string;
  follow_up_instructions?: string;
  discharge_datetime?: string | null;
}

// ---------------------------------------------------------------------------
// Emergency & Triage
// ---------------------------------------------------------------------------

export interface TriageAssessment {
  id: string;
  hospital: string;
  emergency_visit: string;
  er_number?: string;
  triaged_by: string | null;
  triaged_by_name?: string;
  esi_level: 1 | 2 | 3 | 4 | 5 | number;
  esi_display?: string;
  pain_score: number | null;
  vital_snapshot_json: Record<string, unknown>;
  red_flags: string;
  triage_notes: string;
  triaged_at: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface TriageAssessmentCreatePayload {
  emergency_visit: string;
  triaged_by?: string;
  esi_level: number;
  pain_score?: number | null;
  vital_snapshot_json?: Record<string, unknown>;
  red_flags?: string;
  triage_notes?: string;
  triaged_at?: string;
}

export interface EmergencyVisit {
  id: string;
  hospital: string;
  er_number: string;
  patient: string | null;
  temporary_name: string;
  patient_display_name: string;
  arrival_mode: "WALK_IN" | "AMBULANCE" | "POLICE" | "REFERRAL" | string;
  arrival_time: string;
  chief_complaint: string;
  assigned_doctor: string | null;
  assigned_doctor_name: string | null;
  status: "WAITING" | "TRIAGED" | "IN_TREATMENT" | "ADMITTED" | "DISCHARGED" | string;
  disposition: string;
  disposition_time: string | null;
  triage_assessments: TriageAssessment[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface EmergencyVisitCreatePayload {
  patient?: string | null;
  temporary_name?: string;
  arrival_mode: string;
  arrival_time?: string;
  chief_complaint: string;
  assigned_doctor?: string | null;
  status?: string;
  disposition?: string;
}

// ---------------------------------------------------------------------------
// Wards & Beds
// ---------------------------------------------------------------------------

export interface Ward {
  id: string;
  hospital: string;
  hospital_name?: string;
  department: string;
  department_name?: string;
  code: string;
  name: string;
  ward_type: "GENERAL" | "ICU" | "NICU" | "PICU" | "MATERNITY" | "PRIVATE" | "ISOLATION" | string;
  floor: string;
  total_beds: number;
  gender_policy: "ANY" | "MALE" | "FEMALE" | string;
  available_beds_count: number;
  occupied_beds_count: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface WardCreatePayload {
  department: string;
  code: string;
  name: string;
  ward_type: string;
  floor?: string;
  total_beds: number;
  gender_policy?: string;
}

export type BedStatus =
  | "AVAILABLE"
  | "OCCUPIED"
  | "RESERVED"
  | "CLEANING"
  | "MAINTENANCE"
  | string;

export interface Bed {
  id: string;
  hospital: string;
  ward: string;
  ward_code?: string;
  ward_name?: string;
  ward_type?: string;
  bed_number: string;
  bed_type: string;
  status: BedStatus;
  daily_rate: string | number;
  features_json: Record<string, unknown>;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface BedCreatePayload {
  ward: string;
  bed_number: string;
  bed_type: string;
  status?: BedStatus;
  daily_rate?: string | number;
  features_json?: Record<string, unknown>;
}

export interface BedAllocation {
  id: string;
  hospital: string;
  bed: string;
  bed_number?: string;
  ward_id?: string;
  ward_name?: string;
  patient: string;
  patient_name: string;
  admission: string | null;
  allocated_by: string | null;
  allocated_by_name?: string;
  allocated_at: string;
  released_at: string | null;
  transfer_reason: string;
  is_current: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface BedAllocatePayload {
  patient: string;
  admission?: string | null;
  transfer_reason?: string;
}

export interface BedReleasePayload {
  next_status?: "CLEANING" | "AVAILABLE";
  transfer_reason?: string;
}

export interface BedOccupancyWardSummary {
  ward_id: string;
  ward_code: string;
  ward_name: string;
  ward_type: string;
  declared_total_beds: number;
  registered_beds: number;
  available: number;
  occupied: number;
  reserved: number;
  cleaning: number;
  maintenance: number;
  occupancy_rate: number;
}

export interface BedOccupancySummary {
  total_beds: number;
  available_beds: number;
  occupied_beds: number;
  reserved_beds: number;
  cleaning_beds: number;
  maintenance_beds: number;
  occupancy_rate: number;
  by_ward: BedOccupancyWardSummary[];
}

// ---------------------------------------------------------------------------
// Nursing
// ---------------------------------------------------------------------------

export interface NursingCarePlan {
  id: string;
  hospital: string;
  patient: string;
  patient_name: string;
  admission: string | null;
  nurse: string | null;
  nurse_name: string;
  care_diagnosis: string;
  goals: string;
  interventions: string;
  status: "ACTIVE" | "COMPLETED" | "ON_HOLD" | "DISCONTINUED" | string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface NursingCarePlanCreatePayload {
  patient: string;
  admission?: string | null;
  nurse?: string;
  care_diagnosis: string;
  goals: string;
  interventions: string;
  status?: string;
}

export interface MedicationAdministration {
  id: string;
  hospital: string;
  patient: string;
  patient_name: string;
  admission: string | null;
  prescription_item: string | null;
  medicine_name: string;
  dose: string;
  route: string;
  scheduled_time: string;
  administered_time: string | null;
  administered_by: string | null;
  administered_by_name: string;
  status: "SCHEDULED" | "ADMINISTERED" | "HELD" | "MISSED" | "REFUSED" | string;
  notes: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface MedicationAdministrationCreatePayload {
  patient: string;
  admission?: string | null;
  prescription_item?: string | null;
  medicine_name: string;
  dose: string;
  route: string;
  scheduled_time: string;
  status?: string;
  notes?: string;
}

export interface MedicationActionPayload {
  administered_time?: string | null;
  notes?: string;
}

export interface NursingShiftHandover {
  id: string;
  hospital: string;
  ward: string;
  ward_code?: string;
  ward_name?: string;
  outgoing_nurse: string | null;
  outgoing_nurse_name: string;
  incoming_nurse: string | null;
  incoming_nurse_name: string;
  shift_date: string;
  shift_type: "MORNING" | "AFTERNOON" | "NIGHT" | string;
  patient_summary_json: Record<string, unknown> | Array<Record<string, unknown>>;
  critical_alerts: string;
  acknowledged_at: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface NursingShiftHandoverCreatePayload {
  ward: string;
  outgoing_nurse?: string;
  incoming_nurse?: string | null;
  shift_date: string;
  shift_type: string;
  patient_summary_json?: Record<string, unknown> | Array<Record<string, unknown>>;
  critical_alerts?: string;
}

// ---------------------------------------------------------------------------
// Surgery & Operation Theatres
// ---------------------------------------------------------------------------

export interface OperationTheatre {
  id: string;
  hospital: string;
  hospital_name?: string;
  code: string;
  name: string;
  theatre_type: "GENERAL" | "CARDIAC" | "ORTHOPEDIC" | "NEURO" | "HYBRID" | string;
  floor: string;
  status: "AVAILABLE" | "IN_USE" | "STERILIZING" | "MAINTENANCE" | string;
  equipment_summary: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface OperationTheatreCreatePayload {
  code: string;
  name: string;
  theatre_type: string;
  floor?: string;
  status?: string;
  equipment_summary?: string;
}

export interface SurgerySchedule {
  id: string;
  hospital: string;
  surgery_number: string;
  patient: string;
  patient_name: string;
  lead_surgeon: string;
  lead_surgeon_name: string;
  anesthesiologist_name: string;
  operation_theatre: string;
  operation_theatre_code?: string;
  operation_theatre_name?: string;
  procedure_name: string;
  scheduled_start: string;
  scheduled_end: string;
  status: "SCHEDULED" | "PRE_OP" | "IN_PROGRESS" | "RECOVERY" | "COMPLETED" | "CANCELLED" | string;
  pre_op_checklist_done: boolean;
  pre_op_checklist_json: Record<string, unknown>;
  post_op_notes: string;
  estimated_cost: string | number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface SurgeryScheduleCreatePayload {
  patient: string;
  lead_surgeon: string;
  anesthesiologist_name?: string;
  operation_theatre: string;
  procedure_name: string;
  scheduled_start: string;
  scheduled_end: string;
  estimated_cost?: string | number;
  pre_op_checklist_json?: Record<string, unknown>;
}

export interface CompletePreOpPayload {
  pre_op_checklist_json?: Record<string, unknown>;
}

export interface CompleteSurgeryPayload {
  post_op_notes?: string;
  next_status?: "COMPLETED" | "RECOVERY";
  theatre_status?: "STERILIZING" | "AVAILABLE";
}

// ---------------------------------------------------------------------------
// Pharmacy
// ---------------------------------------------------------------------------

export interface Medicine {
  id: string;
  hospital: string;
  sku: string;
  name: string;
  generic_name: string;
  category: string;
  dosage_form: string;
  strength: string;
  unit_price: string | number;
  reorder_level: number;
  current_stock: number;
  is_low_stock: boolean;
  nearest_expiry_date: string | null;
  manufacturer: string;
  requires_prescription: boolean;
  interaction_warnings: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface MedicineCreatePayload {
  sku: string;
  name: string;
  generic_name?: string;
  category: string;
  dosage_form: string;
  strength?: string;
  unit_price: string | number;
  reorder_level: number;
  current_stock?: number;
  manufacturer?: string;
  requires_prescription?: boolean;
  interaction_warnings?: string;
}

export interface MedicineBatch {
  id: string;
  hospital: string;
  medicine: string;
  medicine_name?: string;
  medicine_sku?: string;
  batch_number: string;
  quantity_received: number;
  quantity_remaining: number;
  expiry_date: string;
  cost_price: string | number;
  supplier_name: string;
  is_expired: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface MedicineBatchCreatePayload {
  medicine: string;
  batch_number: string;
  quantity_received: number;
  quantity_remaining: number;
  expiry_date: string;
  cost_price: string | number;
  supplier_name?: string;
}

export interface PrescriptionItem {
  id: string;
  hospital: string;
  prescription: string;
  medicine: string;
  medicine_name?: string;
  medicine_sku?: string;
  unit_price?: string | number;
  dosage: string;
  frequency: string;
  duration_days: number;
  quantity_prescribed: number;
  quantity_dispensed: number;
  remaining_to_dispense: number;
  instructions: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PrescriptionItemInput {
  medicine: string;
  dosage: string;
  frequency: string;
  duration_days: number;
  quantity_prescribed: number;
  instructions?: string;
}

export interface Prescription {
  id: string;
  hospital: string;
  prescription_number: string;
  patient: string;
  patient_name: string;
  doctor: string;
  doctor_name: string;
  opd_visit: string | null;
  ipd_admission: string | null;
  status: "PENDING" | "PARTIALLY_DISPENSED" | "DISPENSED" | "CANCELLED" | string;
  notes: string;
  prescribed_at: string;
  items: PrescriptionItem[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PrescriptionCreatePayload {
  patient: string;
  doctor: string;
  opd_visit?: string | null;
  ipd_admission?: string | null;
  notes?: string;
  prescribed_at?: string;
  items_input?: PrescriptionItemInput[];
}

export interface PharmacyDispense {
  id: string;
  hospital: string;
  prescription: string;
  prescription_number?: string;
  dispensed_by: string | null;
  dispensed_by_name: string;
  dispensed_at: string;
  total_amount: string | number;
  counseling_notes: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface DispenseItemInput {
  prescription_item_id: string;
  quantity: number;
}

export interface DispenseActionPayload {
  items?: DispenseItemInput[];
  counseling_notes?: string;
}

// ---------------------------------------------------------------------------
// Laboratory
// ---------------------------------------------------------------------------

export interface LabTestCatalog {
  id: string;
  hospital: string;
  code: string;
  name: string;
  category: string;
  sample_type: string;
  normal_range_text: string;
  unit: string;
  price: string | number;
  turnaround_hours: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface LabTestCatalogCreatePayload {
  code: string;
  name: string;
  category: string;
  sample_type: string;
  normal_range_text?: string;
  unit?: string;
  price: string | number;
  turnaround_hours?: number;
}

export interface LabResult {
  id: string;
  hospital: string;
  lab_order: string;
  order_number?: string;
  test_name?: string;
  result_value: string;
  reference_range: string;
  unit: string;
  is_abnormal: boolean;
  interpretation: string;
  verified_by: string | null;
  verified_by_name: string;
  verified_at: string | null;
  report_generated_at: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface LabOrder {
  id: string;
  hospital: string;
  order_number: string;
  patient: string;
  patient_name: string;
  patient_mrn: string;
  ordered_by: string | null;
  ordered_by_name: string;
  test: string;
  test_code?: string;
  test_name?: string;
  sample_type?: string;
  priority: "ROUTINE" | "URGENT" | "STAT" | string;
  status: "ORDERED" | "SAMPLE_COLLECTED" | "IN_PROGRESS" | "COMPLETED" | "VERIFIED" | "CANCELLED" | string;
  sample_barcode: string;
  sample_collected_at: string | null;
  completed_at: string | null;
  clinical_notes: string;
  result: LabResult | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface LabOrderCreatePayload {
  patient: string;
  ordered_by?: string;
  test: string;
  priority?: string;
  clinical_notes?: string;
}

export interface CollectSamplePayload {
  sample_barcode?: string;
}

export interface SubmitLabResultPayload {
  result_value: string;
  reference_range?: string;
  unit?: string;
  is_abnormal?: boolean;
  interpretation?: string;
}

// ---------------------------------------------------------------------------
// Radiology
// ---------------------------------------------------------------------------

export interface ImagingRecord {
  id: string;
  hospital: string;
  radiology_order: string;
  order_number?: string;
  modality?: string;
  body_part?: string;
  performed_by: string | null;
  performed_by_name: string;
  radiologist: string | null;
  radiologist_name: string;
  study_uid: string;
  findings: string;
  impression: string;
  image_file: string | null;
  report_generated_at: string | null;
  is_critical: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface RadiologyOrder {
  id: string;
  hospital: string;
  order_number: string;
  patient: string;
  patient_name: string;
  patient_mrn: string;
  ordered_by: string | null;
  ordered_by_name: string;
  modality: "XRAY" | "CT" | "MRI" | "ULTRASOUND" | "MAMMOGRAPHY" | "PET" | string;
  body_part: string;
  clinical_indication: string;
  priority: "ROUTINE" | "URGENT" | "STAT" | string;
  status: "ORDERED" | "SCHEDULED" | "IN_PROGRESS" | "IMAGING_DONE" | "REPORTED" | "CANCELLED" | string;
  scheduled_at: string | null;
  imaging_record: ImagingRecord | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface RadiologyOrderCreatePayload {
  patient: string;
  ordered_by?: string;
  modality: string;
  body_part: string;
  clinical_indication?: string;
  priority?: string;
  scheduled_at?: string | null;
}

export interface ScheduleRadiologyPayload {
  scheduled_at: string;
}

export interface CompleteImagingPayload {
  performed_by?: string | null;
  study_uid?: string;
  findings?: string;
  image_file?: File | null;
}

export interface FinalizeRadiologyReportPayload {
  radiologist?: string | null;
  findings?: string;
  impression: string;
  is_critical?: boolean;
}

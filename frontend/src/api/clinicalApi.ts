import { api } from "./client";
import type {
  Allergy,
  AllergyCreatePayload,
  Appointment,
  AppointmentCreatePayload,
  AppointmentQueue,
  ClinicalNote,
  ClinicalNoteCreatePayload,
  CompleteOPDConsultationPayload,
  Diagnosis,
  DiagnosisCreatePayload,
  DischargeSummary,
  DischargeSummaryCreatePayload,
  Doctor,
  DoctorCreatePayload,
  DoctorPortalSummary,
  DoctorSchedule,
  DoctorScheduleCreatePayload,
  EmergencyVisit,
  EmergencyVisitCreatePayload,
  IPDAdmission,
  IPDAdmissionCreatePayload,
  IPDRoundNote,
  IPDRoundNoteCreatePayload,
  ListQueryParams,
  MedicalRecord,
  MedicalRecordCreatePayload,
  OPDVisit,
  OPDVisitCreatePayload,
  PaginatedResponse,
  PatientTimelineResponse,
  TriageAssessment,
  TriageAssessmentCreatePayload,
  VitalSign,
  VitalSignCreatePayload,
} from "../types";

export const clinicalApi = {
  // EMR - Medical Records
  listMedicalRecords: async (params?: ListQueryParams): Promise<PaginatedResponse<MedicalRecord>> => {
    const res = await api.get<PaginatedResponse<MedicalRecord>>("/emr/medical-records/", { params });
    return res.data;
  },
  getMedicalRecord: async (id: string): Promise<MedicalRecord> => {
    const res = await api.get<MedicalRecord>(`/emr/medical-records/${id}/`);
    return res.data;
  },
  createMedicalRecord: async (payload: MedicalRecordCreatePayload): Promise<MedicalRecord> => {
    const res = await api.post<MedicalRecord>("/emr/medical-records/", payload);
    return res.data;
  },
  updateMedicalRecord: async (
    id: string,
    payload: Partial<MedicalRecordCreatePayload>
  ): Promise<MedicalRecord> => {
    const res = await api.patch<MedicalRecord>(`/emr/medical-records/${id}/`, payload);
    return res.data;
  },
  deleteMedicalRecord: async (id: string): Promise<void> => {
    await api.delete(`/emr/medical-records/${id}/`);
  },
  getPatientTimeline: async (patientId?: string): Promise<PatientTimelineResponse> => {
    const res = await api.get<PatientTimelineResponse>("/emr/medical-records/patient_timeline/", {
      params: patientId ? { patient_id: patientId } : undefined,
    });
    return res.data;
  },
  getRecordTimeline: async (recordId: string): Promise<PatientTimelineResponse> => {
    const res = await api.get<PatientTimelineResponse>(
      `/emr/medical-records/${recordId}/patient_timeline/`
    );
    return res.data;
  },

  // EMR - Vitals
  listVitals: async (params?: ListQueryParams): Promise<PaginatedResponse<VitalSign>> => {
    const res = await api.get<PaginatedResponse<VitalSign>>("/emr/vitals/", { params });
    return res.data;
  },
  getVital: async (id: string): Promise<VitalSign> => {
    const res = await api.get<VitalSign>(`/emr/vitals/${id}/`);
    return res.data;
  },
  createVital: async (payload: VitalSignCreatePayload): Promise<VitalSign> => {
    const res = await api.post<VitalSign>("/emr/vitals/", payload);
    return res.data;
  },
  updateVital: async (id: string, payload: Partial<VitalSignCreatePayload>): Promise<VitalSign> => {
    const res = await api.patch<VitalSign>(`/emr/vitals/${id}/`, payload);
    return res.data;
  },
  deleteVital: async (id: string): Promise<void> => {
    await api.delete(`/emr/vitals/${id}/`);
  },

  // EMR - Allergies
  listAllergies: async (params?: ListQueryParams): Promise<PaginatedResponse<Allergy>> => {
    const res = await api.get<PaginatedResponse<Allergy>>("/emr/allergies/", { params });
    return res.data;
  },
  getAllergy: async (id: string): Promise<Allergy> => {
    const res = await api.get<Allergy>(`/emr/allergies/${id}/`);
    return res.data;
  },
  createAllergy: async (payload: AllergyCreatePayload): Promise<Allergy> => {
    const res = await api.post<Allergy>("/emr/allergies/", payload);
    return res.data;
  },
  updateAllergy: async (id: string, payload: Partial<AllergyCreatePayload>): Promise<Allergy> => {
    const res = await api.patch<Allergy>(`/emr/allergies/${id}/`, payload);
    return res.data;
  },
  deleteAllergy: async (id: string): Promise<void> => {
    await api.delete(`/emr/allergies/${id}/`);
  },

  // EMR - Diagnoses
  listDiagnoses: async (params?: ListQueryParams): Promise<PaginatedResponse<Diagnosis>> => {
    const res = await api.get<PaginatedResponse<Diagnosis>>("/emr/diagnoses/", { params });
    return res.data;
  },
  getDiagnosis: async (id: string): Promise<Diagnosis> => {
    const res = await api.get<Diagnosis>(`/emr/diagnoses/${id}/`);
    return res.data;
  },
  createDiagnosis: async (payload: DiagnosisCreatePayload): Promise<Diagnosis> => {
    const res = await api.post<Diagnosis>("/emr/diagnoses/", payload);
    return res.data;
  },
  updateDiagnosis: async (id: string, payload: Partial<DiagnosisCreatePayload>): Promise<Diagnosis> => {
    const res = await api.patch<Diagnosis>(`/emr/diagnoses/${id}/`, payload);
    return res.data;
  },
  deleteDiagnosis: async (id: string): Promise<void> => {
    await api.delete(`/emr/diagnoses/${id}/`);
  },

  // EMR - Clinical Notes
  listClinicalNotes: async (params?: ListQueryParams): Promise<PaginatedResponse<ClinicalNote>> => {
    const res = await api.get<PaginatedResponse<ClinicalNote>>("/emr/clinical-notes/", { params });
    return res.data;
  },
  getClinicalNote: async (id: string): Promise<ClinicalNote> => {
    const res = await api.get<ClinicalNote>(`/emr/clinical-notes/${id}/`);
    return res.data;
  },
  createClinicalNote: async (payload: ClinicalNoteCreatePayload): Promise<ClinicalNote> => {
    const res = await api.post<ClinicalNote>("/emr/clinical-notes/", payload);
    return res.data;
  },
  updateClinicalNote: async (
    id: string,
    payload: Partial<ClinicalNoteCreatePayload>
  ): Promise<ClinicalNote> => {
    const res = await api.patch<ClinicalNote>(`/emr/clinical-notes/${id}/`, payload);
    return res.data;
  },
  deleteClinicalNote: async (id: string): Promise<void> => {
    await api.delete(`/emr/clinical-notes/${id}/`);
  },
  signClinicalNote: async (id: string): Promise<ClinicalNote> => {
    const res = await api.post<ClinicalNote>(`/emr/clinical-notes/${id}/sign/`);
    return res.data;
  },

  // Doctors & Schedules
  listDoctors: async (params?: ListQueryParams): Promise<PaginatedResponse<Doctor>> => {
    const res = await api.get<PaginatedResponse<Doctor>>("/doctors/doctors/", { params });
    return res.data;
  },
  getDoctor: async (id: string): Promise<Doctor> => {
    const res = await api.get<Doctor>(`/doctors/doctors/${id}/`);
    return res.data;
  },
  createDoctor: async (payload: DoctorCreatePayload): Promise<Doctor> => {
    const res = await api.post<Doctor>("/doctors/doctors/", payload);
    return res.data;
  },
  updateDoctor: async (id: string, payload: Partial<DoctorCreatePayload>): Promise<Doctor> => {
    const res = await api.patch<Doctor>(`/doctors/doctors/${id}/`, payload);
    return res.data;
  },
  deleteDoctor: async (id: string): Promise<void> => {
    await api.delete(`/doctors/doctors/${id}/`);
  },
  getDoctorPortalSummary: async (doctorId?: string): Promise<DoctorPortalSummary> => {
    const res = await api.get<DoctorPortalSummary>("/doctors/doctors/portal_summary/", {
      params: doctorId ? { doctor_id: doctorId } : undefined,
    });
    return res.data;
  },
  listDoctorSchedules: async (params?: ListQueryParams): Promise<PaginatedResponse<DoctorSchedule>> => {
    const res = await api.get<PaginatedResponse<DoctorSchedule>>("/doctors/schedules/", { params });
    return res.data;
  },
  createDoctorSchedule: async (payload: DoctorScheduleCreatePayload): Promise<DoctorSchedule> => {
    const res = await api.post<DoctorSchedule>("/doctors/schedules/", payload);
    return res.data;
  },
  updateDoctorSchedule: async (
    id: string,
    payload: Partial<DoctorScheduleCreatePayload>
  ): Promise<DoctorSchedule> => {
    const res = await api.patch<DoctorSchedule>(`/doctors/schedules/${id}/`, payload);
    return res.data;
  },
  deleteDoctorSchedule: async (id: string): Promise<void> => {
    await api.delete(`/doctors/schedules/${id}/`);
  },

  // Appointments & Queues
  listAppointments: async (params?: ListQueryParams): Promise<PaginatedResponse<Appointment>> => {
    const res = await api.get<PaginatedResponse<Appointment>>("/appointments/appointments/", { params });
    return res.data;
  },
  getAppointment: async (id: string): Promise<Appointment> => {
    const res = await api.get<Appointment>(`/appointments/appointments/${id}/`);
    return res.data;
  },
  createAppointment: async (payload: AppointmentCreatePayload): Promise<Appointment> => {
    const res = await api.post<Appointment>("/appointments/appointments/", payload);
    return res.data;
  },
  updateAppointment: async (
    id: string,
    payload: Partial<AppointmentCreatePayload> & { status?: string; noshow_risk_score?: string | number }
  ): Promise<Appointment> => {
    const res = await api.patch<Appointment>(`/appointments/appointments/${id}/`, payload);
    return res.data;
  },
  deleteAppointment: async (id: string): Promise<void> => {
    await api.delete(`/appointments/appointments/${id}/`);
  },
  checkInAppointment: async (id: string): Promise<Appointment> => {
    const res = await api.post<Appointment>(`/appointments/appointments/${id}/check_in/`);
    return res.data;
  },
  startAppointment: async (id: string): Promise<Appointment> => {
    const res = await api.post<Appointment>(`/appointments/appointments/${id}/start/`);
    return res.data;
  },
  completeAppointment: async (id: string): Promise<Appointment> => {
    const res = await api.post<Appointment>(`/appointments/appointments/${id}/complete/`);
    return res.data;
  },
  cancelAppointment: async (id: string, cancelled_reason?: string): Promise<Appointment> => {
    const res = await api.post<Appointment>(`/appointments/appointments/${id}/cancel/`, {
      cancelled_reason: cancelled_reason ?? "",
    });
    return res.data;
  },
  markNoShowAppointment: async (id: string): Promise<Appointment> => {
    const res = await api.post<Appointment>(`/appointments/appointments/${id}/mark_noshow/`);
    return res.data;
  },
  listQueues: async (params?: ListQueryParams): Promise<PaginatedResponse<AppointmentQueue>> => {
    const res = await api.get<PaginatedResponse<AppointmentQueue>>("/appointments/queues/", { params });
    return res.data;
  },
  updateQueue: async (
    id: string,
    payload: Partial<Pick<AppointmentQueue, "queue_status" | "priority_score">>
  ): Promise<AppointmentQueue> => {
    const res = await api.patch<AppointmentQueue>(`/appointments/queues/${id}/`, payload);
    return res.data;
  },

  // OPD
  listOPDVisits: async (params?: ListQueryParams): Promise<PaginatedResponse<OPDVisit>> => {
    const res = await api.get<PaginatedResponse<OPDVisit>>("/opd/visits/", { params });
    return res.data;
  },
  getOPDVisit: async (id: string): Promise<OPDVisit> => {
    const res = await api.get<OPDVisit>(`/opd/visits/${id}/`);
    return res.data;
  },
  createOPDVisit: async (payload: OPDVisitCreatePayload): Promise<OPDVisit> => {
    const res = await api.post<OPDVisit>("/opd/visits/", payload);
    return res.data;
  },
  updateOPDVisit: async (id: string, payload: Partial<OPDVisitCreatePayload>): Promise<OPDVisit> => {
    const res = await api.patch<OPDVisit>(`/opd/visits/${id}/`, payload);
    return res.data;
  },
  deleteOPDVisit: async (id: string): Promise<void> => {
    await api.delete(`/opd/visits/${id}/`);
  },
  startOPDConsultation: async (id: string): Promise<OPDVisit> => {
    const res = await api.post<OPDVisit>(`/opd/visits/${id}/start_consultation/`);
    return res.data;
  },
  completeOPDConsultation: async (
    id: string,
    payload?: CompleteOPDConsultationPayload
  ): Promise<OPDVisit> => {
    const res = await api.post<OPDVisit>(`/opd/visits/${id}/complete_consultation/`, payload ?? {});
    return res.data;
  },

  // IPD
  listIPDAdmissions: async (params?: ListQueryParams): Promise<PaginatedResponse<IPDAdmission>> => {
    const res = await api.get<PaginatedResponse<IPDAdmission>>("/ipd/admissions/", { params });
    return res.data;
  },
  getIPDAdmission: async (id: string): Promise<IPDAdmission> => {
    const res = await api.get<IPDAdmission>(`/ipd/admissions/${id}/`);
    return res.data;
  },
  createIPDAdmission: async (payload: IPDAdmissionCreatePayload): Promise<IPDAdmission> => {
    const res = await api.post<IPDAdmission>("/ipd/admissions/", payload);
    return res.data;
  },
  updateIPDAdmission: async (
    id: string,
    payload: Partial<IPDAdmissionCreatePayload> & { status?: string }
  ): Promise<IPDAdmission> => {
    const res = await api.patch<IPDAdmission>(`/ipd/admissions/${id}/`, payload);
    return res.data;
  },
  deleteIPDAdmission: async (id: string): Promise<void> => {
    await api.delete(`/ipd/admissions/${id}/`);
  },
  listRoundNotes: async (params?: ListQueryParams): Promise<PaginatedResponse<IPDRoundNote>> => {
    const res = await api.get<PaginatedResponse<IPDRoundNote>>("/ipd/round-notes/", { params });
    return res.data;
  },
  createRoundNote: async (payload: IPDRoundNoteCreatePayload): Promise<IPDRoundNote> => {
    const res = await api.post<IPDRoundNote>("/ipd/round-notes/", payload);
    return res.data;
  },
  updateRoundNote: async (
    id: string,
    payload: Partial<IPDRoundNoteCreatePayload>
  ): Promise<IPDRoundNote> => {
    const res = await api.patch<IPDRoundNote>(`/ipd/round-notes/${id}/`, payload);
    return res.data;
  },
  deleteRoundNote: async (id: string): Promise<void> => {
    await api.delete(`/ipd/round-notes/${id}/`);
  },
  listDischargeSummaries: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<DischargeSummary>> => {
    const res = await api.get<PaginatedResponse<DischargeSummary>>("/ipd/discharge-summaries/", {
      params,
    });
    return res.data;
  },
  getDischargeSummary: async (id: string): Promise<DischargeSummary> => {
    const res = await api.get<DischargeSummary>(`/ipd/discharge-summaries/${id}/`);
    return res.data;
  },
  createDischargeSummary: async (
    payload: DischargeSummaryCreatePayload
  ): Promise<DischargeSummary> => {
    const res = await api.post<DischargeSummary>("/ipd/discharge-summaries/", payload);
    return res.data;
  },
  updateDischargeSummary: async (
    id: string,
    payload: Partial<DischargeSummaryCreatePayload>
  ): Promise<DischargeSummary> => {
    const res = await api.patch<DischargeSummary>(`/ipd/discharge-summaries/${id}/`, payload);
    return res.data;
  },
  finalizeDischargeSummary: async (id: string): Promise<DischargeSummary> => {
    const res = await api.post<DischargeSummary>(`/ipd/discharge-summaries/${id}/finalize/`);
    return res.data;
  },

  // Emergency & Triage
  listEmergencyVisits: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<EmergencyVisit>> => {
    const res = await api.get<PaginatedResponse<EmergencyVisit>>("/emergency/visits/", { params });
    return res.data;
  },
  getEmergencyVisit: async (id: string): Promise<EmergencyVisit> => {
    const res = await api.get<EmergencyVisit>(`/emergency/visits/${id}/`);
    return res.data;
  },
  createEmergencyVisit: async (payload: EmergencyVisitCreatePayload): Promise<EmergencyVisit> => {
    const res = await api.post<EmergencyVisit>("/emergency/visits/", payload);
    return res.data;
  },
  updateEmergencyVisit: async (
    id: string,
    payload: Partial<EmergencyVisitCreatePayload> & { disposition_time?: string | null }
  ): Promise<EmergencyVisit> => {
    const res = await api.patch<EmergencyVisit>(`/emergency/visits/${id}/`, payload);
    return res.data;
  },
  deleteEmergencyVisit: async (id: string): Promise<void> => {
    await api.delete(`/emergency/visits/${id}/`);
  },
  listTriageAssessments: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<TriageAssessment>> => {
    const res = await api.get<PaginatedResponse<TriageAssessment>>("/emergency/triage/", { params });
    return res.data;
  },
  createTriageAssessment: async (
    payload: TriageAssessmentCreatePayload
  ): Promise<TriageAssessment> => {
    const res = await api.post<TriageAssessment>("/emergency/triage/", payload);
    return res.data;
  },
  updateTriageAssessment: async (
    id: string,
    payload: Partial<TriageAssessmentCreatePayload>
  ): Promise<TriageAssessment> => {
    const res = await api.patch<TriageAssessment>(`/emergency/triage/${id}/`, payload);
    return res.data;
  },
};

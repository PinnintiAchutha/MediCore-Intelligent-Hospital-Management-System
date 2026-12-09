import { api } from "./client";
import type {
  ListQueryParams,
  PaginatedResponse,
  Patient,
  PatientCreatePayload,
  PatientDocument,
  PatientPortalSummary,
  PatientUpdatePayload,
} from "../types";

export const patientsApi = {
  // Patients
  listPatients: async (params?: ListQueryParams): Promise<PaginatedResponse<Patient>> => {
    const res = await api.get<PaginatedResponse<Patient>>("/patients/patients/", { params });
    return res.data;
  },

  getPatient: async (id: string): Promise<Patient> => {
    const res = await api.get<Patient>(`/patients/patients/${id}/`);
    return res.data;
  },

  createPatient: async (payload: PatientCreatePayload): Promise<Patient> => {
    const res = await api.post<Patient>("/patients/patients/", payload);
    return res.data;
  },

  updatePatient: async (id: string, payload: PatientUpdatePayload): Promise<Patient> => {
    const res = await api.patch<Patient>(`/patients/patients/${id}/`, payload);
    return res.data;
  },

  deletePatient: async (id: string): Promise<void> => {
    await api.delete(`/patients/patients/${id}/`);
  },

  getMyProfile: async (patientId?: string): Promise<Patient> => {
    const res = await api.get<Patient>("/patients/patients/my_profile/", {
      params: patientId ? { patient_id: patientId } : undefined,
    });
    return res.data;
  },

  getPortalSummary: async (patientId?: string): Promise<PatientPortalSummary> => {
    const res = await api.get<PatientPortalSummary>("/patients/patients/portal_summary/", {
      params: patientId ? { patient_id: patientId } : undefined,
    });
    return res.data;
  },

  // Patient Documents
  listDocuments: async (params?: ListQueryParams): Promise<PaginatedResponse<PatientDocument>> => {
    const res = await api.get<PaginatedResponse<PatientDocument>>("/patients/documents/", { params });
    return res.data;
  },

  getDocument: async (id: string): Promise<PatientDocument> => {
    const res = await api.get<PatientDocument>(`/patients/documents/${id}/`);
    return res.data;
  },

  uploadDocument: async (payload: {
    patient: string;
    document_type: string;
    title: string;
    file: File;
    ocr_extracted_text?: string;
    ai_classified_category?: string;
  }): Promise<PatientDocument> => {
    const formData = new FormData();
    formData.append("patient", payload.patient);
    formData.append("document_type", payload.document_type);
    formData.append("title", payload.title);
    formData.append("file", payload.file);
    if (payload.ocr_extracted_text) {
      formData.append("ocr_extracted_text", payload.ocr_extracted_text);
    }
    if (payload.ai_classified_category) {
      formData.append("ai_classified_category", payload.ai_classified_category);
    }
    const res = await api.post<PatientDocument>("/patients/documents/", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return res.data;
  },

  updateDocument: async (
    id: string,
    payload: Partial<Pick<PatientDocument, "document_type" | "title" | "ocr_extracted_text" | "ai_classified_category">>
  ): Promise<PatientDocument> => {
    const res = await api.patch<PatientDocument>(`/patients/documents/${id}/`, payload);
    return res.data;
  },

  deleteDocument: async (id: string): Promise<void> => {
    await api.delete(`/patients/documents/${id}/`);
  },
};

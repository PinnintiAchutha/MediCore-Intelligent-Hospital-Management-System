import { api } from "./client";
import type {
  CollectSamplePayload,
  CompleteImagingPayload,
  FinalizeRadiologyReportPayload,
  ImagingRecord,
  LabOrder,
  LabOrderCreatePayload,
  LabResult,
  LabTestCatalog,
  LabTestCatalogCreatePayload,
  ListQueryParams,
  PaginatedResponse,
  RadiologyOrder,
  RadiologyOrderCreatePayload,
  ScheduleRadiologyPayload,
  SubmitLabResultPayload,
} from "../types";

export const diagnosticsApi = {
  // Laboratory Catalog
  listLabCatalog: async (params?: ListQueryParams): Promise<PaginatedResponse<LabTestCatalog>> => {
    const res = await api.get<PaginatedResponse<LabTestCatalog>>("/laboratory/catalog/", { params });
    return res.data;
  },
  createLabTest: async (payload: LabTestCatalogCreatePayload): Promise<LabTestCatalog> => {
    const res = await api.post<LabTestCatalog>("/laboratory/catalog/", payload);
    return res.data;
  },
  updateLabTest: async (
    id: string,
    payload: Partial<LabTestCatalogCreatePayload>
  ): Promise<LabTestCatalog> => {
    const res = await api.patch<LabTestCatalog>(`/laboratory/catalog/${id}/`, payload);
    return res.data;
  },
  deleteLabTest: async (id: string): Promise<void> => {
    await api.delete(`/laboratory/catalog/${id}/`);
  },

  // Laboratory Orders & Results
  listLabOrders: async (params?: ListQueryParams): Promise<PaginatedResponse<LabOrder>> => {
    const res = await api.get<PaginatedResponse<LabOrder>>("/laboratory/orders/", { params });
    return res.data;
  },
  getLabOrder: async (id: string): Promise<LabOrder> => {
    const res = await api.get<LabOrder>(`/laboratory/orders/${id}/`);
    return res.data;
  },
  createLabOrder: async (payload: LabOrderCreatePayload): Promise<LabOrder> => {
    const res = await api.post<LabOrder>("/laboratory/orders/", payload);
    return res.data;
  },
  updateLabOrder: async (
    id: string,
    payload: Partial<LabOrderCreatePayload>
  ): Promise<LabOrder> => {
    const res = await api.patch<LabOrder>(`/laboratory/orders/${id}/`, payload);
    return res.data;
  },
  deleteLabOrder: async (id: string): Promise<void> => {
    await api.delete(`/laboratory/orders/${id}/`);
  },
  collectLabSample: async (id: string, payload?: CollectSamplePayload): Promise<LabOrder> => {
    const res = await api.post<LabOrder>(`/laboratory/orders/${id}/collect_sample/`, payload ?? {});
    return res.data;
  },
  submitLabResult: async (id: string, payload: SubmitLabResultPayload): Promise<LabOrder> => {
    const res = await api.post<LabOrder>(`/laboratory/orders/${id}/submit_result/`, payload);
    return res.data;
  },
  verifyLabOrder: async (id: string): Promise<LabOrder> => {
    const res = await api.post<LabOrder>(`/laboratory/orders/${id}/verify/`);
    return res.data;
  },
  downloadLabReport: async (id: string): Promise<Blob> => {
    const res = await api.get<Blob>(`/laboratory/orders/${id}/download_report/`, {
      responseType: "blob",
    });
    return res.data;
  },
  listLabResults: async (params?: ListQueryParams): Promise<PaginatedResponse<LabResult>> => {
    const res = await api.get<PaginatedResponse<LabResult>>("/laboratory/results/", { params });
    return res.data;
  },

  // Radiology Orders & Imaging Records
  listRadiologyOrders: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<RadiologyOrder>> => {
    const res = await api.get<PaginatedResponse<RadiologyOrder>>("/radiology/orders/", { params });
    return res.data;
  },
  getRadiologyOrder: async (id: string): Promise<RadiologyOrder> => {
    const res = await api.get<RadiologyOrder>(`/radiology/orders/${id}/`);
    return res.data;
  },
  createRadiologyOrder: async (payload: RadiologyOrderCreatePayload): Promise<RadiologyOrder> => {
    const res = await api.post<RadiologyOrder>("/radiology/orders/", payload);
    return res.data;
  },
  updateRadiologyOrder: async (
    id: string,
    payload: Partial<RadiologyOrderCreatePayload>
  ): Promise<RadiologyOrder> => {
    const res = await api.patch<RadiologyOrder>(`/radiology/orders/${id}/`, payload);
    return res.data;
  },
  deleteRadiologyOrder: async (id: string): Promise<void> => {
    await api.delete(`/radiology/orders/${id}/`);
  },
  scheduleRadiologyOrder: async (
    id: string,
    payload: ScheduleRadiologyPayload
  ): Promise<RadiologyOrder> => {
    const res = await api.post<RadiologyOrder>(`/radiology/orders/${id}/schedule/`, payload);
    return res.data;
  },
  completeImaging: async (
    id: string,
    payload?: CompleteImagingPayload
  ): Promise<RadiologyOrder> => {
    if (payload?.image_file) {
      const formData = new FormData();
      if (payload.performed_by) formData.append("performed_by", payload.performed_by);
      if (payload.study_uid) formData.append("study_uid", payload.study_uid);
      if (payload.findings) formData.append("findings", payload.findings);
      formData.append("image_file", payload.image_file);
      const res = await api.post<RadiologyOrder>(
        `/radiology/orders/${id}/complete_imaging/`,
        formData,
        { headers: { "Content-Type": "multipart/form-data" } }
      );
      return res.data;
    }
    const res = await api.post<RadiologyOrder>(
      `/radiology/orders/${id}/complete_imaging/`,
      payload ?? {}
    );
    return res.data;
  },
  finalizeRadiologyReport: async (
    id: string,
    payload: FinalizeRadiologyReportPayload
  ): Promise<RadiologyOrder> => {
    const res = await api.post<RadiologyOrder>(`/radiology/orders/${id}/finalize_report/`, payload);
    return res.data;
  },
  listImagingRecords: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<ImagingRecord>> => {
    const res = await api.get<PaginatedResponse<ImagingRecord>>("/radiology/records/", { params });
    return res.data;
  },
};

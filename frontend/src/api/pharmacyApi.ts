import { api } from "./client";
import type {
  DispenseActionPayload,
  ListQueryParams,
  Medicine,
  MedicineBatch,
  MedicineBatchCreatePayload,
  MedicineCreatePayload,
  PaginatedResponse,
  PharmacyDispense,
  Prescription,
  PrescriptionCreatePayload,
  PrescriptionItem,
  PrescriptionItemInput,
} from "../types";

export const pharmacyApi = {
  // Medicines
  listMedicines: async (params?: ListQueryParams): Promise<PaginatedResponse<Medicine>> => {
    const res = await api.get<PaginatedResponse<Medicine>>("/pharmacy/medicines/", { params });
    return res.data;
  },
  getMedicine: async (id: string): Promise<Medicine> => {
    const res = await api.get<Medicine>(`/pharmacy/medicines/${id}/`);
    return res.data;
  },
  createMedicine: async (payload: MedicineCreatePayload): Promise<Medicine> => {
    const res = await api.post<Medicine>("/pharmacy/medicines/", payload);
    return res.data;
  },
  updateMedicine: async (id: string, payload: Partial<MedicineCreatePayload>): Promise<Medicine> => {
    const res = await api.patch<Medicine>(`/pharmacy/medicines/${id}/`, payload);
    return res.data;
  },
  deleteMedicine: async (id: string): Promise<void> => {
    await api.delete(`/pharmacy/medicines/${id}/`);
  },
  getLowStockMedicines: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<Medicine> | Medicine[]> => {
    const res = await api.get<PaginatedResponse<Medicine> | Medicine[]>(
      "/pharmacy/medicines/low_stock/",
      { params }
    );
    return res.data;
  },
  getExpiringSoonMedicines: async (
    days = 30,
    params?: ListQueryParams
  ): Promise<PaginatedResponse<Medicine> | Medicine[]> => {
    const res = await api.get<PaginatedResponse<Medicine> | Medicine[]>(
      "/pharmacy/medicines/expiring_soon/",
      { params: { ...params, days } }
    );
    return res.data;
  },

  // Medicine Batches
  listBatches: async (params?: ListQueryParams): Promise<PaginatedResponse<MedicineBatch>> => {
    const res = await api.get<PaginatedResponse<MedicineBatch>>("/pharmacy/batches/", { params });
    return res.data;
  },
  createBatch: async (payload: MedicineBatchCreatePayload): Promise<MedicineBatch> => {
    const res = await api.post<MedicineBatch>("/pharmacy/batches/", payload);
    return res.data;
  },
  updateBatch: async (
    id: string,
    payload: Partial<MedicineBatchCreatePayload>
  ): Promise<MedicineBatch> => {
    const res = await api.patch<MedicineBatch>(`/pharmacy/batches/${id}/`, payload);
    return res.data;
  },
  deleteBatch: async (id: string): Promise<void> => {
    await api.delete(`/pharmacy/batches/${id}/`);
  },

  // Prescriptions
  listPrescriptions: async (params?: ListQueryParams): Promise<PaginatedResponse<Prescription>> => {
    const res = await api.get<PaginatedResponse<Prescription>>("/pharmacy/prescriptions/", {
      params,
    });
    return res.data;
  },
  getPrescription: async (id: string): Promise<Prescription> => {
    const res = await api.get<Prescription>(`/pharmacy/prescriptions/${id}/`);
    return res.data;
  },
  createPrescription: async (payload: PrescriptionCreatePayload): Promise<Prescription> => {
    const res = await api.post<Prescription>("/pharmacy/prescriptions/", payload);
    return res.data;
  },
  updatePrescription: async (
    id: string,
    payload: Partial<PrescriptionCreatePayload>
  ): Promise<Prescription> => {
    const res = await api.patch<Prescription>(`/pharmacy/prescriptions/${id}/`, payload);
    return res.data;
  },
  deletePrescription: async (id: string): Promise<void> => {
    await api.delete(`/pharmacy/prescriptions/${id}/`);
  },
  dispensePrescription: async (
    id: string,
    payload?: DispenseActionPayload
  ): Promise<PharmacyDispense> => {
    const res = await api.post<PharmacyDispense>(
      `/pharmacy/prescriptions/${id}/dispense/`,
      payload ?? {}
    );
    return res.data;
  },

  // Prescription Items & Dispenses
  listPrescriptionItems: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<PrescriptionItem>> => {
    const res = await api.get<PaginatedResponse<PrescriptionItem>>(
      "/pharmacy/prescription-items/",
      { params }
    );
    return res.data;
  },
  createPrescriptionItem: async (
    payload: PrescriptionItemInput & { prescription: string }
  ): Promise<PrescriptionItem> => {
    const res = await api.post<PrescriptionItem>("/pharmacy/prescription-items/", payload);
    return res.data;
  },
  listDispenses: async (params?: ListQueryParams): Promise<PaginatedResponse<PharmacyDispense>> => {
    const res = await api.get<PaginatedResponse<PharmacyDispense>>("/pharmacy/dispenses/", {
      params,
    });
    return res.data;
  },
};

import { api } from "./client";
import type {
  Bed,
  BedAllocatePayload,
  BedAllocation,
  BedCreatePayload,
  BedOccupancySummary,
  BedReleasePayload,
  CompletePreOpPayload,
  CompleteSurgeryPayload,
  ListQueryParams,
  MedicationActionPayload,
  MedicationAdministration,
  MedicationAdministrationCreatePayload,
  NursingCarePlan,
  NursingCarePlanCreatePayload,
  NursingShiftHandover,
  NursingShiftHandoverCreatePayload,
  OperationTheatre,
  OperationTheatreCreatePayload,
  PaginatedResponse,
  SurgerySchedule,
  SurgeryScheduleCreatePayload,
  Ward,
  WardCreatePayload,
} from "../types";

export const wardsNursingSurgeryApi = {
  // Wards
  listWards: async (params?: ListQueryParams): Promise<PaginatedResponse<Ward>> => {
    const res = await api.get<PaginatedResponse<Ward>>("/wards/wards/", { params });
    return res.data;
  },
  getWard: async (id: string): Promise<Ward> => {
    const res = await api.get<Ward>(`/wards/wards/${id}/`);
    return res.data;
  },
  createWard: async (payload: WardCreatePayload): Promise<Ward> => {
    const res = await api.post<Ward>("/wards/wards/", payload);
    return res.data;
  },
  updateWard: async (id: string, payload: Partial<WardCreatePayload>): Promise<Ward> => {
    const res = await api.patch<Ward>(`/wards/wards/${id}/`, payload);
    return res.data;
  },
  deleteWard: async (id: string): Promise<void> => {
    await api.delete(`/wards/wards/${id}/`);
  },

  // Beds
  listBeds: async (params?: ListQueryParams): Promise<PaginatedResponse<Bed>> => {
    const res = await api.get<PaginatedResponse<Bed>>("/wards/beds/", { params });
    return res.data;
  },
  getBed: async (id: string): Promise<Bed> => {
    const res = await api.get<Bed>(`/wards/beds/${id}/`);
    return res.data;
  },
  createBed: async (payload: BedCreatePayload): Promise<Bed> => {
    const res = await api.post<Bed>("/wards/beds/", payload);
    return res.data;
  },
  updateBed: async (id: string, payload: Partial<BedCreatePayload>): Promise<Bed> => {
    const res = await api.patch<Bed>(`/wards/beds/${id}/`, payload);
    return res.data;
  },
  deleteBed: async (id: string): Promise<void> => {
    await api.delete(`/wards/beds/${id}/`);
  },
  allocateBed: async (bedId: string, payload: BedAllocatePayload): Promise<BedAllocation> => {
    const res = await api.post<BedAllocation>(`/wards/beds/${bedId}/allocate/`, payload);
    return res.data;
  },
  releaseBed: async (bedId: string, payload?: BedReleasePayload): Promise<Bed> => {
    const res = await api.post<Bed>(`/wards/beds/${bedId}/release/`, payload ?? {});
    return res.data;
  },
  markBedClean: async (bedId: string): Promise<Bed> => {
    const res = await api.post<Bed>(`/wards/beds/${bedId}/mark_clean/`);
    return res.data;
  },
  getBedOccupancySummary: async (wardId?: string): Promise<BedOccupancySummary> => {
    const res = await api.get<BedOccupancySummary>("/wards/beds/occupancy_summary/", {
      params: wardId ? { ward: wardId } : undefined,
    });
    return res.data;
  },

  // Bed Allocations
  listBedAllocations: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<BedAllocation>> => {
    const res = await api.get<PaginatedResponse<BedAllocation>>("/wards/allocations/", { params });
    return res.data;
  },

  // Nursing Care Plans
  listCarePlans: async (params?: ListQueryParams): Promise<PaginatedResponse<NursingCarePlan>> => {
    const res = await api.get<PaginatedResponse<NursingCarePlan>>("/nursing/care-plans/", {
      params,
    });
    return res.data;
  },
  createCarePlan: async (payload: NursingCarePlanCreatePayload): Promise<NursingCarePlan> => {
    const res = await api.post<NursingCarePlan>("/nursing/care-plans/", payload);
    return res.data;
  },
  updateCarePlan: async (
    id: string,
    payload: Partial<NursingCarePlanCreatePayload>
  ): Promise<NursingCarePlan> => {
    const res = await api.patch<NursingCarePlan>(`/nursing/care-plans/${id}/`, payload);
    return res.data;
  },
  deleteCarePlan: async (id: string): Promise<void> => {
    await api.delete(`/nursing/care-plans/${id}/`);
  },

  // Medication Administration (MAR)
  listMedications: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<MedicationAdministration>> => {
    const res = await api.get<PaginatedResponse<MedicationAdministration>>("/nursing/medications/", {
      params,
    });
    return res.data;
  },
  createMedication: async (
    payload: MedicationAdministrationCreatePayload
  ): Promise<MedicationAdministration> => {
    const res = await api.post<MedicationAdministration>("/nursing/medications/", payload);
    return res.data;
  },
  updateMedication: async (
    id: string,
    payload: Partial<MedicationAdministrationCreatePayload>
  ): Promise<MedicationAdministration> => {
    const res = await api.patch<MedicationAdministration>(`/nursing/medications/${id}/`, payload);
    return res.data;
  },
  administerMedication: async (
    id: string,
    payload?: MedicationActionPayload
  ): Promise<MedicationAdministration> => {
    const res = await api.post<MedicationAdministration>(
      `/nursing/medications/${id}/administer/`,
      payload ?? {}
    );
    return res.data;
  },
  holdMedication: async (
    id: string,
    payload?: MedicationActionPayload
  ): Promise<MedicationAdministration> => {
    const res = await api.post<MedicationAdministration>(
      `/nursing/medications/${id}/hold/`,
      payload ?? {}
    );
    return res.data;
  },

  // Nursing Shift Handovers
  listHandovers: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<NursingShiftHandover>> => {
    const res = await api.get<PaginatedResponse<NursingShiftHandover>>("/nursing/handovers/", {
      params,
    });
    return res.data;
  },
  createHandover: async (
    payload: NursingShiftHandoverCreatePayload
  ): Promise<NursingShiftHandover> => {
    const res = await api.post<NursingShiftHandover>("/nursing/handovers/", payload);
    return res.data;
  },
  updateHandover: async (
    id: string,
    payload: Partial<NursingShiftHandoverCreatePayload>
  ): Promise<NursingShiftHandover> => {
    const res = await api.patch<NursingShiftHandover>(`/nursing/handovers/${id}/`, payload);
    return res.data;
  },
  acknowledgeHandover: async (id: string): Promise<NursingShiftHandover> => {
    const res = await api.post<NursingShiftHandover>(`/nursing/handovers/${id}/acknowledge/`);
    return res.data;
  },

  // Operation Theatres
  listOperationTheatres: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<OperationTheatre>> => {
    const res = await api.get<PaginatedResponse<OperationTheatre>>("/surgery/theatres/", { params });
    return res.data;
  },
  getOperationTheatre: async (id: string): Promise<OperationTheatre> => {
    const res = await api.get<OperationTheatre>(`/surgery/theatres/${id}/`);
    return res.data;
  },
  createOperationTheatre: async (
    payload: OperationTheatreCreatePayload
  ): Promise<OperationTheatre> => {
    const res = await api.post<OperationTheatre>("/surgery/theatres/", payload);
    return res.data;
  },
  updateOperationTheatre: async (
    id: string,
    payload: Partial<OperationTheatreCreatePayload>
  ): Promise<OperationTheatre> => {
    const res = await api.patch<OperationTheatre>(`/surgery/theatres/${id}/`, payload);
    return res.data;
  },
  deleteOperationTheatre: async (id: string): Promise<void> => {
    await api.delete(`/surgery/theatres/${id}/`);
  },

  // Surgery Schedules
  listSurgerySchedules: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<SurgerySchedule>> => {
    const res = await api.get<PaginatedResponse<SurgerySchedule>>("/surgery/schedules/", { params });
    return res.data;
  },
  getSurgerySchedule: async (id: string): Promise<SurgerySchedule> => {
    const res = await api.get<SurgerySchedule>(`/surgery/schedules/${id}/`);
    return res.data;
  },
  createSurgerySchedule: async (
    payload: SurgeryScheduleCreatePayload
  ): Promise<SurgerySchedule> => {
    const res = await api.post<SurgerySchedule>("/surgery/schedules/", payload);
    return res.data;
  },
  updateSurgerySchedule: async (
    id: string,
    payload: Partial<SurgeryScheduleCreatePayload> & { status?: string; post_op_notes?: string }
  ): Promise<SurgerySchedule> => {
    const res = await api.patch<SurgerySchedule>(`/surgery/schedules/${id}/`, payload);
    return res.data;
  },
  deleteSurgerySchedule: async (id: string): Promise<void> => {
    await api.delete(`/surgery/schedules/${id}/`);
  },
  completePreOp: async (
    id: string,
    payload?: CompletePreOpPayload
  ): Promise<SurgerySchedule> => {
    const res = await api.post<SurgerySchedule>(
      `/surgery/schedules/${id}/complete_pre_op/`,
      payload ?? {}
    );
    return res.data;
  },
  startSurgery: async (id: string): Promise<SurgerySchedule> => {
    const res = await api.post<SurgerySchedule>(`/surgery/schedules/${id}/start_surgery/`);
    return res.data;
  },
  completeSurgery: async (
    id: string,
    payload?: CompleteSurgeryPayload
  ): Promise<SurgerySchedule> => {
    const res = await api.post<SurgerySchedule>(
      `/surgery/schedules/${id}/complete_surgery/`,
      payload ?? {}
    );
    return res.data;
  },
};

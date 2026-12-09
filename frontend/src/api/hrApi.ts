import { api } from "./client";
import type {
  AttendanceRecord,
  AttendanceRecordCreatePayload,
  ListQueryParams,
  PaginatedResponse,
  PayrollRun,
  PayrollRunCreatePayload,
  Payslip,
  ShiftSchedule,
  ShiftScheduleCreatePayload,
  StaffProfile,
  StaffProfileCreatePayload,
} from "../types";

export const hrApi = {
  // Staff Profiles
  listStaff: async (params?: ListQueryParams): Promise<PaginatedResponse<StaffProfile>> => {
    const res = await api.get<PaginatedResponse<StaffProfile>>("/hr/staff/", { params });
    return res.data;
  },
  getStaff: async (id: string): Promise<StaffProfile> => {
    const res = await api.get<StaffProfile>(`/hr/staff/${id}/`);
    return res.data;
  },
  createStaff: async (payload: StaffProfileCreatePayload): Promise<StaffProfile> => {
    const res = await api.post<StaffProfile>("/hr/staff/", payload);
    return res.data;
  },
  updateStaff: async (
    id: string,
    payload: Partial<StaffProfileCreatePayload>
  ): Promise<StaffProfile> => {
    const res = await api.patch<StaffProfile>(`/hr/staff/${id}/`, payload);
    return res.data;
  },
  deleteStaff: async (id: string): Promise<void> => {
    await api.delete(`/hr/staff/${id}/`);
  },

  // Shift Schedules
  listShifts: async (params?: ListQueryParams): Promise<PaginatedResponse<ShiftSchedule>> => {
    const res = await api.get<PaginatedResponse<ShiftSchedule>>("/hr/shifts/", { params });
    return res.data;
  },
  createShift: async (payload: ShiftScheduleCreatePayload): Promise<ShiftSchedule> => {
    const res = await api.post<ShiftSchedule>("/hr/shifts/", payload);
    return res.data;
  },
  updateShift: async (
    id: string,
    payload: Partial<ShiftScheduleCreatePayload>
  ): Promise<ShiftSchedule> => {
    const res = await api.patch<ShiftSchedule>(`/hr/shifts/${id}/`, payload);
    return res.data;
  },
  deleteShift: async (id: string): Promise<void> => {
    await api.delete(`/hr/shifts/${id}/`);
  },

  // Attendance Records
  listAttendance: async (params?: ListQueryParams): Promise<PaginatedResponse<AttendanceRecord>> => {
    const res = await api.get<PaginatedResponse<AttendanceRecord>>("/hr/attendance/", { params });
    return res.data;
  },
  createAttendance: async (payload: AttendanceRecordCreatePayload): Promise<AttendanceRecord> => {
    const res = await api.post<AttendanceRecord>("/hr/attendance/", payload);
    return res.data;
  },
  updateAttendance: async (
    id: string,
    payload: Partial<AttendanceRecordCreatePayload>
  ): Promise<AttendanceRecord> => {
    const res = await api.patch<AttendanceRecord>(`/hr/attendance/${id}/`, payload);
    return res.data;
  },
  deleteAttendance: async (id: string): Promise<void> => {
    await api.delete(`/hr/attendance/${id}/`);
  },

  // Payroll Runs
  listPayrollRuns: async (params?: ListQueryParams): Promise<PaginatedResponse<PayrollRun>> => {
    const res = await api.get<PaginatedResponse<PayrollRun>>("/hr/payroll-runs/", { params });
    return res.data;
  },
  getPayrollRun: async (id: string): Promise<PayrollRun> => {
    const res = await api.get<PayrollRun>(`/hr/payroll-runs/${id}/`);
    return res.data;
  },
  createPayrollRun: async (payload: PayrollRunCreatePayload): Promise<PayrollRun> => {
    const res = await api.post<PayrollRun>("/hr/payroll-runs/", payload);
    return res.data;
  },
  updatePayrollRun: async (
    id: string,
    payload: Partial<PayrollRunCreatePayload>
  ): Promise<PayrollRun> => {
    const res = await api.patch<PayrollRun>(`/hr/payroll-runs/${id}/`, payload);
    return res.data;
  },
  generatePayslips: async (id: string): Promise<PayrollRun> => {
    const res = await api.post<PayrollRun>(`/hr/payroll-runs/${id}/generate_payslips/`);
    return res.data;
  },
  approveAndPayPayroll: async (id: string): Promise<PayrollRun> => {
    const res = await api.post<PayrollRun>(`/hr/payroll-runs/${id}/approve_and_pay/`);
    return res.data;
  },

  // Payslips
  listPayslips: async (params?: ListQueryParams): Promise<PaginatedResponse<Payslip>> => {
    const res = await api.get<PaginatedResponse<Payslip>>("/hr/payslips/", { params });
    return res.data;
  },
  getPayslip: async (id: string): Promise<Payslip> => {
    const res = await api.get<Payslip>(`/hr/payslips/${id}/`);
    return res.data;
  },
};

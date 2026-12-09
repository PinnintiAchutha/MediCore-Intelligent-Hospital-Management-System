export type UserRole =
  | "super_admin"
  | "hospital_admin"
  | "doctor"
  | "nurse"
  | "receptionist"
  | "pharmacist"
  | "lab_tech"
  | "accountant"
  | "hr_manager"
  | "patient";

export interface User {
  id: string;
  email: string;
  username: string;
  first_name: string;
  last_name: string;
  full_name: string;
  role: UserRole;
  hospital: string | null;
  hospital_name?: string;
  phone?: string;
  employee_id?: string;
  mfa_enabled: boolean;
  is_active: boolean;
  last_login?: string | null;
  date_joined?: string;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface ListQueryParams {
  page?: number;
  page_size?: number;
  search?: string;
  ordering?: string;
  [key: string]: string | number | boolean | undefined | null;
}

export interface DashboardKPICard {
  key: string;
  label: string;
  value: string | number;
  unit?: string;
  category?: string;
}

export interface DashboardResponse {
  role: UserRole;
  scope: string;
  hospital_id: string | null;
  generated_at: string;
  kpi_cards: DashboardKPICard[];
  summary: Record<string, Record<string, number | string>>;
  admissions_trend: Array<{ date: string; admissions: number; discharges: number }>;
  department_workload: Array<{ department: string; visits: number; active_admissions: number }>;
  revenue_vs_collections: Array<{ month?: string; label?: string; billed: number; collected: number }>;
  bed_occupancy_by_ward: Array<{ ward: string; occupied: number; available: number; total: number }>;
  appointment_status_breakdown: Array<{ status: string; count: number }>;
}

export * from "./clinical";
export * from "./ancillary";
export * from "./finance";
export * from "./hr";
export * from "./admin";
export * from "./ai";

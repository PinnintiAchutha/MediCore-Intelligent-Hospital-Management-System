// ---------------------------------------------------------------------------
// Human Resources & Payroll
// ---------------------------------------------------------------------------

export interface StaffProfile {
  id: string;
  hospital: string;
  user: string;
  user_email: string;
  user_name: string;
  department: string | null;
  department_name: string;
  employee_code: string;
  designation: string;
  employment_type: "FULL_TIME" | "PART_TIME" | "CONTRACT" | "LOCUM" | string;
  join_date: string;
  base_salary: string | number;
  bank_account_masked: string;
  emergency_contact: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface StaffProfileCreatePayload {
  user: string;
  department?: string | null;
  employee_code: string;
  designation: string;
  employment_type: string;
  join_date: string;
  base_salary: string | number;
  bank_account?: string;
  emergency_contact?: string;
}

export interface ShiftSchedule {
  id: string;
  hospital: string;
  staff: string;
  staff_code?: string;
  staff_name: string;
  shift_name: string;
  shift_date: string;
  start_time: string;
  end_time: string;
  ward_or_dept: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ShiftScheduleCreatePayload {
  staff: string;
  shift_name: string;
  shift_date: string;
  start_time: string;
  end_time: string;
  ward_or_dept?: string;
}

export interface AttendanceRecord {
  id: string;
  hospital: string;
  staff: string;
  staff_code?: string;
  staff_name: string;
  date: string;
  check_in: string | null;
  check_out: string | null;
  status: "PRESENT" | "ABSENT" | "HALF_DAY" | "ON_LEAVE" | "HOLIDAY" | string;
  hours_worked: string | number | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface AttendanceRecordCreatePayload {
  staff: string;
  date: string;
  check_in?: string | null;
  check_out?: string | null;
  status: string;
  hours_worked?: string | number | null;
}

export interface Payslip {
  id: string;
  hospital: string;
  payroll_run: string;
  payroll_month?: number;
  payroll_year?: number;
  staff: string;
  staff_code?: string;
  staff_name: string;
  basic_salary: string | number;
  allowances: string | number;
  overtime_pay: string | number;
  deductions: string | number;
  tax: string | number;
  net_salary: string | number;
  paid_status: "PENDING" | "PAID" | string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PayrollRun {
  id: string;
  hospital: string;
  payroll_month: number;
  payroll_year: number;
  status: "DRAFT" | "PROCESSED" | "APPROVED" | "PAID" | string;
  total_gross: string | number;
  total_deductions: string | number;
  total_net: string | number;
  processed_by: string | null;
  processed_by_name: string;
  processed_at: string | null;
  payslip_count: number;
  payslips: Payslip[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PayrollRunCreatePayload {
  payroll_month: number;
  payroll_year: number;
}

import React, { useEffect, useState } from "react";
import { CalendarClock, ClipboardCheck, Eye, Plus, UserPlus, Wallet } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { StatusBadge } from "../../components/StatusBadge";

interface StaffProfile {
  id: string;
  user: string;
  user_email?: string;
  user_name?: string;
  staff_name?: string;
  department?: string | null;
  department_name?: string;
  employee_code: string;
  designation: string;
  employment_type: string;
  join_date: string;
  base_salary: string | number;
  bank_account_masked?: string;
}

interface ShiftSchedule {
  id: string;
  staff: string;
  staff_code?: string;
  staff_name?: string;
  shift_name: string;
  shift_date: string;
  start_time: string;
  end_time: string;
  ward_or_dept: string;
}

interface AttendanceRecord {
  id: string;
  staff: string;
  staff_code?: string;
  staff_name?: string;
  date: string;
  hours_worked: string | number;
  status: string;
}

interface PayrollRun {
  id: string;
  payroll_month: number;
  payroll_year: number;
  total_gross: string | number;
  total_deductions: string | number;
  total_net: string | number;
  payslip_count?: number;
  status: string;
}

interface Payslip {
  id: string;
  payroll_run: string;
  payroll_month: number;
  payroll_year: number;
  staff: string;
  staff_code?: string;
  staff_name?: string;
  basic_salary: string | number;
  allowances: string | number;
  overtime_pay: string | number;
  deductions: string | number;
  tax: string | number;
  net_salary: string | number;
  paid_status: string;
}

interface UserOption {
  id: string;
  email: string;
  full_name?: string;
  role?: string;
}

interface DepartmentOption {
  id: string;
  code: string;
  name: string;
}

const EMPLOYMENT_TYPES = ["FULL_TIME", "PART_TIME", "CONTRACT", "VISITING"] as const;
const SHIFT_NAMES = ["MORNING", "EVENING", "NIGHT", "ON_CALL"] as const;
const ATTENDANCE_STATUSES = ["PRESENT", "ABSENT", "LATE", "LEAVE", "HALF_DAY"] as const;
const PAYROLL_STATUSES = ["DRAFT", "PROCESSED", "APPROVED", "PAID"] as const;

function extractError(err: unknown, fallback: string): string {
  const data = (err as { response?: { data?: Record<string, unknown> } })?.response?.data;
  if (!data) return fallback;
  if (typeof data.detail === "string") return data.detail;
  const firstEntry = Object.entries(data).find(([k]) => k !== "error");
  if (firstEntry) {
    const [field, val] = firstEntry;
    if (Array.isArray(val) && val.length > 0) return `${field}: ${String(val[0])}`;
    if (typeof val === "string") return `${field}: ${val}`;
  }
  return fallback;
}

export const HrPage: React.FC = () => {
  const [tab, setTab] = useState<"staff" | "shifts" | "attendance" | "payroll" | "payslips">("staff");
  const [staff, setStaff] = useState<StaffProfile[]>([]);
  const [shifts, setShifts] = useState<ShiftSchedule[]>([]);
  const [attendance, setAttendance] = useState<AttendanceRecord[]>([]);
  const [payroll, setPayroll] = useState<PayrollRun[]>([]);
  const [payslips, setPayslips] = useState<Payslip[]>([]);
  const [users, setUsers] = useState<UserOption[]>([]);
  const [departments, setDepartments] = useState<DepartmentOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalError, setModalError] = useState<string | null>(null);

  // Search & filters
  const [staffSearch, setStaffSearch] = useState("");
  const [empTypeFilter, setEmpTypeFilter] = useState("");
  const [shiftSearch, setShiftSearch] = useState("");
  const [shiftNameFilter, setShiftNameFilter] = useState("");
  const [attSearch, setAttSearch] = useState("");
  const [attStatusFilter, setAttStatusFilter] = useState("");
  const [payrollStatusFilter, setPayrollStatusFilter] = useState("");
  const [payslipSearch, setPayslipSearch] = useState("");
  const [payslipStatusFilter, setPayslipStatusFilter] = useState("");

  // Modals
  const [staffModalOpen, setStaffModalOpen] = useState(false);
  const [shiftModalOpen, setShiftModalOpen] = useState(false);
  const [attModalOpen, setAttModalOpen] = useState(false);
  const [payrollModalOpen, setPayrollModalOpen] = useState(false);
  const [selectedPayslip, setSelectedPayslip] = useState<Payslip | null>(null);

  const [staffForm, setStaffForm] = useState({
    user: "",
    department: "",
    employee_code: "",
    designation: "",
    employment_type: "FULL_TIME",
    join_date: new Date().toISOString().slice(0, 10),
    base_salary: "4500.00",
    bank_account: "",
    emergency_contact: "",
  });

  const [shiftForm, setShiftForm] = useState({
    staff: "",
    shift_name: "MORNING",
    shift_date: new Date().toISOString().slice(0, 10),
    start_time: "08:00",
    end_time: "16:00",
    ward_or_dept: "",
  });

  const [attForm, setAttForm] = useState({
    staff: "",
    date: new Date().toISOString().slice(0, 10),
    status: "PRESENT",
    hours_worked: "8.00",
  });

  const now = new Date();
  const [payrollForm, setPayrollForm] = useState({
    payroll_month: now.getMonth() + 1,
    payroll_year: now.getFullYear(),
  });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const staffParams: Record<string, string> = {};
      if (staffSearch) staffParams.search = staffSearch;
      if (empTypeFilter) staffParams.employment_type = empTypeFilter;

      const shiftParams: Record<string, string> = {};
      if (shiftSearch) shiftParams.search = shiftSearch;
      if (shiftNameFilter) shiftParams.shift_name = shiftNameFilter;

      const attParams: Record<string, string> = {};
      if (attSearch) attParams.search = attSearch;
      if (attStatusFilter) attParams.status = attStatusFilter;

      const prParams: Record<string, string> = {};
      if (payrollStatusFilter) prParams.status = payrollStatusFilter;

      const psParams: Record<string, string> = {};
      if (payslipSearch) psParams.search = payslipSearch;
      if (payslipStatusFilter) psParams.paid_status = payslipStatusFilter;

      const [s, sh, att, pr, ps, usrs, depts] = await Promise.all([
        api.get("/hr/staff/", { params: staffParams }),
        api.get("/hr/shifts/", { params: shiftParams }),
        api.get("/hr/attendance/", { params: attParams }),
        api.get("/hr/payroll-runs/", { params: prParams }),
        api.get("/hr/payslips/", { params: psParams }),
        api.get("/auth/users/?page_size=100").catch(() => ({ data: { results: [] } })),
        api.get("/hospitals/departments/?page_size=100").catch(() => ({ data: { results: [] } })),
      ]);

      setStaff(s.data.results ?? []);
      setShifts(sh.data.results ?? []);
      setAttendance(att.data.results ?? []);
      setPayroll(pr.data.results ?? []);
      setPayslips(ps.data.results ?? []);
      setUsers(usrs.data.results ?? []);
      setDepartments(depts.data.results ?? []);
    } catch {
      setError("Failed to load HR & payroll data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [
    staffSearch,
    empTypeFilter,
    shiftSearch,
    shiftNameFilter,
    attSearch,
    attStatusFilter,
    payrollStatusFilter,
    payslipSearch,
    payslipStatusFilter,
  ]);

  const payrollAction = async (id: string, action: string) => {
    setError(null);
    try {
      await api.post(`/hr/payroll-runs/${id}/${action}/`, {});
      loadData();
    } catch (err: unknown) {
      setError(extractError(err, `Failed to execute ${action}.`));
    }
  };

  const handleOnboardStaff = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await api.post("/hr/staff/", {
        user: staffForm.user,
        department: staffForm.department || null,
        employee_code: staffForm.employee_code,
        designation: staffForm.designation,
        employment_type: staffForm.employment_type,
        join_date: staffForm.join_date,
        base_salary: Number(staffForm.base_salary),
        bank_account: staffForm.bank_account,
        emergency_contact: staffForm.emergency_contact,
      });
      setStaffModalOpen(false);
      setStaffForm({
        user: "",
        department: "",
        employee_code: "",
        designation: "",
        employment_type: "FULL_TIME",
        join_date: new Date().toISOString().slice(0, 10),
        base_salary: "4500.00",
        bank_account: "",
        emergency_contact: "",
      });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to onboard staff profile."));
    }
  };

  const handleAssignShift = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await api.post("/hr/shifts/", shiftForm);
      setShiftModalOpen(false);
      setShiftForm({
        staff: "",
        shift_name: "MORNING",
        shift_date: new Date().toISOString().slice(0, 10),
        start_time: "08:00",
        end_time: "16:00",
        ward_or_dept: "",
      });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to assign shift."));
    }
  };

  const handleLogAttendance = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await api.post("/hr/attendance/", {
        ...attForm,
        hours_worked: Number(attForm.hours_worked),
      });
      setAttModalOpen(false);
      setAttForm({
        staff: "",
        date: new Date().toISOString().slice(0, 10),
        status: "PRESENT",
        hours_worked: "8.00",
      });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to log attendance."));
    }
  };

  const handleCreatePayroll = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await api.post("/hr/payroll-runs/", {
        payroll_month: Number(payrollForm.payroll_month),
        payroll_year: Number(payrollForm.payroll_year),
      });
      setPayrollModalOpen(false);
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to create payroll run."));
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {(
            [
              ["staff", "Staff Directory"],
              ["shifts", "Shift Roster"],
              ["attendance", "Attendance"],
              ["payroll", "Payroll Runs"],
              ["payslips", "Payslips Viewer"],
            ] as const
          ).map(([k, label]) => (
            <button
              key={k}
              type="button"
              onClick={() => setTab(k)}
              className={`rounded-lg px-4 py-2 text-xs font-semibold ${
                tab === k ? "bg-medicore-600 text-white" : "border border-slate-200 bg-white text-slate-700"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => {
              setModalError(null);
              setStaffModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3 py-2 text-xs font-semibold text-white hover:bg-medicore-700"
          >
            <UserPlus className="h-4 w-4" /> Onboard Staff
          </button>
          <button
            type="button"
            onClick={() => {
              setModalError(null);
              setShiftModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <CalendarClock className="h-4 w-4" /> Assign Shift
          </button>
          <button
            type="button"
            onClick={() => {
              setModalError(null);
              setAttModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <ClipboardCheck className="h-4 w-4" /> Log Attendance
          </button>
          <button
            type="button"
            onClick={() => {
              setModalError(null);
              setPayrollModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-teal-600 bg-teal-50 px-3 py-2 text-xs font-semibold text-teal-800 hover:bg-teal-100"
          >
            <Wallet className="h-4 w-4" /> Create Payroll Run
          </button>
        </div>
      </div>

      {tab === "staff" && (
        <DataTable
          title="Hospital Staff Directory"
          loading={loading}
          error={error}
          data={staff}
          search={staffSearch}
          onSearchChange={setStaffSearch}
          actions={
            <select
              value={empTypeFilter}
              onChange={(e) => setEmpTypeFilter(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="">All Employment Types</option>
              {EMPLOYMENT_TYPES.map((et) => (
                <option key={et} value={et}>
                  {et.replace(/_/g, " ")}
                </option>
              ))}
            </select>
          }
          columns={[
            { key: "employee_code", header: "Emp Code" },
            {
              key: "user_name",
              header: "Name",
              render: (r) => r.user_name || r.staff_name || r.user_email || "—",
            },
            { key: "designation", header: "Designation" },
            { key: "department_name", header: "Department" },
            { key: "employment_type", header: "Type" },
            { key: "base_salary", header: "Base Salary ($)" },
            { key: "bank_account_masked", header: "Bank Account" },
          ]}
        />
      )}

      {tab === "shifts" && (
        <DataTable
          title="Staff Shift Schedules"
          loading={loading}
          error={error}
          data={shifts}
          search={shiftSearch}
          onSearchChange={setShiftSearch}
          actions={
            <select
              value={shiftNameFilter}
              onChange={(e) => setShiftNameFilter(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="">All Shifts</option>
              {SHIFT_NAMES.map((sn) => (
                <option key={sn} value={sn}>
                  {sn.replace(/_/g, " ")}
                </option>
              ))}
            </select>
          }
          columns={[
            { key: "staff_code", header: "Code" },
            { key: "staff_name", header: "Staff" },
            { key: "shift_name", header: "Shift" },
            { key: "shift_date", header: "Date" },
            { key: "start_time", header: "Start" },
            { key: "end_time", header: "End" },
            { key: "ward_or_dept", header: "Unit" },
          ]}
        />
      )}

      {tab === "attendance" && (
        <DataTable
          title="Staff Attendance Records"
          loading={loading}
          error={error}
          data={attendance}
          search={attSearch}
          onSearchChange={setAttSearch}
          actions={
            <select
              value={attStatusFilter}
              onChange={(e) => setAttStatusFilter(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="">All Statuses</option>
              {ATTENDANCE_STATUSES.map((st) => (
                <option key={st} value={st}>
                  {st.replace(/_/g, " ")}
                </option>
              ))}
            </select>
          }
          columns={[
            { key: "staff_code", header: "Code" },
            { key: "staff_name", header: "Staff" },
            { key: "date", header: "Date" },
            { key: "hours_worked", header: "Hours" },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
          ]}
        />
      )}

      {tab === "payroll" && (
        <DataTable
          title="Monthly Payroll Runs"
          loading={loading}
          error={error}
          data={payroll}
          actions={
            <div className="flex items-center gap-2">
              <select
                value={payrollStatusFilter}
                onChange={(e) => setPayrollStatusFilter(e.target.value)}
                className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
              >
                <option value="">All Statuses</option>
                {PAYROLL_STATUSES.map((st) => (
                  <option key={st} value={st}>
                    {st}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={() => {
                  setModalError(null);
                  setPayrollModalOpen(true);
                }}
                className="inline-flex items-center gap-1 rounded-lg bg-medicore-600 px-3 py-1.5 text-xs font-semibold text-white"
              >
                <Plus className="h-3.5 w-3.5" /> New Run
              </button>
            </div>
          }
          columns={[
            { key: "period", header: "Period", render: (r) => `${r.payroll_month}/${r.payroll_year}` },
            { key: "payslip_count", header: "Payslips" },
            { key: "total_gross", header: "Gross ($)" },
            { key: "total_deductions", header: "Deductions ($)" },
            { key: "total_net", header: "Net ($)" },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
            {
              key: "actions",
              header: "Payroll Actions",
              render: (r) => (
                <div className="flex gap-1.5">
                  {r.status === "DRAFT" && (
                    <button
                      type="button"
                      onClick={() => payrollAction(String(r.id), "generate_payslips")}
                      className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white"
                    >
                      Generate Payslips
                    </button>
                  )}
                  {(r.status === "PROCESSED" || r.status === "APPROVED") && (
                    <button
                      type="button"
                      onClick={() => payrollAction(String(r.id), "approve_and_pay")}
                      className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white"
                    >
                      Approve & Pay
                    </button>
                  )}
                </div>
              ),
            },
          ]}
        />
      )}

      {tab === "payslips" && (
        <DataTable
          title="Staff Payslips Viewer"
          loading={loading}
          error={error}
          data={payslips}
          search={payslipSearch}
          onSearchChange={setPayslipSearch}
          actions={
            <select
              value={payslipStatusFilter}
              onChange={(e) => setPayslipStatusFilter(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="">All Payment Statuses</option>
              <option value="PENDING">Pending</option>
              <option value="PAID">Paid</option>
            </select>
          }
          columns={[
            {
              key: "period",
              header: "Period",
              render: (r) => `${r.payroll_month}/${r.payroll_year}`,
            },
            { key: "staff_code", header: "Emp Code" },
            { key: "staff_name", header: "Staff" },
            { key: "basic_salary", header: "Basic ($)" },
            { key: "overtime_pay", header: "Overtime ($)" },
            { key: "deductions", header: "Deductions ($)" },
            { key: "tax", header: "Tax ($)" },
            { key: "net_salary", header: "Net Salary ($)" },
            { key: "paid_status", header: "Status", render: (r) => <StatusBadge status={String(r.paid_status)} /> },
            {
              key: "actions",
              header: "Details",
              render: (r) => (
                <button
                  type="button"
                  onClick={() => setSelectedPayslip(r)}
                  className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  <Eye className="h-3.5 w-3.5" /> View
                </button>
              ),
            },
          ]}
        />
      )}

      {/* Onboard Staff Profile Modal */}
      <Modal open={staffModalOpen} title="Onboard Staff Profile" onClose={() => setStaffModalOpen(false)}>
        <form onSubmit={handleOnboardStaff} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 sm:col-span-2">
              {modalError}
            </div>
          )}
          {users.length > 0 ? (
            <select
              required
              value={staffForm.user}
              onChange={(e) => setStaffForm({ ...staffForm, user: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:col-span-2"
            >
              <option value="">Select User Account...</option>
              {users.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.full_name || u.email} ({u.email}) — {u.role}
                </option>
              ))}
            </select>
          ) : (
            <input
              required
              placeholder="User Account UUID"
              value={staffForm.user}
              onChange={(e) => setStaffForm({ ...staffForm, user: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:col-span-2"
            />
          )}
          <input
            required
            placeholder="Employee Code (e.g. EMP-104)"
            value={staffForm.employee_code}
            onChange={(e) => setStaffForm({ ...staffForm, employee_code: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            required
            placeholder="Designation (e.g. Senior Nurse)"
            value={staffForm.designation}
            onChange={(e) => setStaffForm({ ...staffForm, designation: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <select
            value={staffForm.department}
            onChange={(e) => setStaffForm({ ...staffForm, department: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Department (optional)...</option>
            {departments.map((d) => (
              <option key={d.id} value={d.id}>
                {d.code} — {d.name}
              </option>
            ))}
          </select>
          <select
            value={staffForm.employment_type}
            onChange={(e) => setStaffForm({ ...staffForm, employment_type: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {EMPLOYMENT_TYPES.map((et) => (
              <option key={et} value={et}>
                {et.replace(/_/g, " ")}
              </option>
            ))}
          </select>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Join Date</label>
            <input
              type="date"
              required
              value={staffForm.join_date}
              onChange={(e) => setStaffForm({ ...staffForm, join_date: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Monthly Base Salary ($)</label>
            <input
              type="number"
              step="0.01"
              min="0"
              required
              value={staffForm.base_salary}
              onChange={(e) => setStaffForm({ ...staffForm, base_salary: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <input
            placeholder="Bank Account Number (Encrypted at rest)"
            value={staffForm.bank_account}
            onChange={(e) => setStaffForm({ ...staffForm, bank_account: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:col-span-2"
          />
          <input
            placeholder="Emergency Contact"
            value={staffForm.emergency_contact}
            onChange={(e) => setStaffForm({ ...staffForm, emergency_contact: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:col-span-2"
          />
          <div className="flex justify-end gap-2 sm:col-span-2">
            <button
              type="button"
              onClick={() => setStaffModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Onboard Staff
            </button>
          </div>
        </form>
      </Modal>

      {/* Assign Shift Modal */}
      <Modal open={shiftModalOpen} title="Assign Staff Shift" onClose={() => setShiftModalOpen(false)}>
        <form onSubmit={handleAssignShift} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 sm:col-span-2">
              {modalError}
            </div>
          )}
          <select
            required
            value={shiftForm.staff}
            onChange={(e) => setShiftForm({ ...shiftForm, staff: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:col-span-2"
          >
            <option value="">Select Staff Member...</option>
            {staff.map((s) => (
              <option key={s.id} value={s.id}>
                {s.employee_code} — {s.user_name || s.user_email} ({s.designation})
              </option>
            ))}
          </select>
          <select
            value={shiftForm.shift_name}
            onChange={(e) => setShiftForm({ ...shiftForm, shift_name: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {SHIFT_NAMES.map((sn) => (
              <option key={sn} value={sn}>
                {sn.replace(/_/g, " ")}
              </option>
            ))}
          </select>
          <input
            type="date"
            required
            value={shiftForm.shift_date}
            onChange={(e) => setShiftForm({ ...shiftForm, shift_date: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Start Time</label>
            <input
              type="time"
              required
              value={shiftForm.start_time}
              onChange={(e) => setShiftForm({ ...shiftForm, start_time: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">End Time</label>
            <input
              type="time"
              required
              value={shiftForm.end_time}
              onChange={(e) => setShiftForm({ ...shiftForm, end_time: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <input
            placeholder="Ward or Department (e.g. ICU-1)"
            value={shiftForm.ward_or_dept}
            onChange={(e) => setShiftForm({ ...shiftForm, ward_or_dept: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:col-span-2"
          />
          <div className="flex justify-end gap-2 sm:col-span-2">
            <button
              type="button"
              onClick={() => setShiftModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Assign Shift
            </button>
          </div>
        </form>
      </Modal>

      {/* Log Attendance Modal */}
      <Modal open={attModalOpen} title="Log Staff Attendance" onClose={() => setAttModalOpen(false)}>
        <form onSubmit={handleLogAttendance} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 sm:col-span-2">
              {modalError}
            </div>
          )}
          <select
            required
            value={attForm.staff}
            onChange={(e) => setAttForm({ ...attForm, staff: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:col-span-2"
          >
            <option value="">Select Staff Member...</option>
            {staff.map((s) => (
              <option key={s.id} value={s.id}>
                {s.employee_code} — {s.user_name || s.user_email}
              </option>
            ))}
          </select>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Date</label>
            <input
              type="date"
              required
              value={attForm.date}
              onChange={(e) => setAttForm({ ...attForm, date: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Status</label>
            <select
              value={attForm.status}
              onChange={(e) => setAttForm({ ...attForm, status: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {ATTENDANCE_STATUSES.map((st) => (
                <option key={st} value={st}>
                  {st.replace(/_/g, " ")}
                </option>
              ))}
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-slate-600">Hours Worked</label>
            <input
              type="number"
              step="0.25"
              min="0"
              max="24"
              required
              value={attForm.hours_worked}
              onChange={(e) => setAttForm({ ...attForm, hours_worked: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2 sm:col-span-2">
            <button
              type="button"
              onClick={() => setAttModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Save Attendance
            </button>
          </div>
        </form>
      </Modal>

      {/* Create Payroll Run Modal */}
      <Modal open={payrollModalOpen} title="Create Monthly Payroll Run" onClose={() => setPayrollModalOpen(false)}>
        <form onSubmit={handleCreatePayroll} className="space-y-4">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {modalError}
            </div>
          )}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Month (1–12)</label>
              <input
                type="number"
                min="1"
                max="12"
                required
                value={payrollForm.payroll_month}
                onChange={(e) => setPayrollForm({ ...payrollForm, payroll_month: Number(e.target.value) })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Year</label>
              <input
                type="number"
                min="2000"
                max="2100"
                required
                value={payrollForm.payroll_year}
                onChange={(e) => setPayrollForm({ ...payrollForm, payroll_year: Number(e.target.value) })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setPayrollModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white">
              Create Payroll Run
            </button>
          </div>
        </form>
      </Modal>

      {/* Payslip Detail Modal */}
      <Modal
        open={Boolean(selectedPayslip)}
        title={`Payslip Breakdown${selectedPayslip ? ` — ${selectedPayslip.staff_name}` : ""}`}
        onClose={() => setSelectedPayslip(null)}
      >
        {selectedPayslip && (
          <div className="space-y-3 text-sm">
            <div className="flex items-center justify-between rounded-lg bg-slate-50 px-4 py-3">
              <div>
                <div className="font-semibold text-slate-900">{selectedPayslip.staff_name}</div>
                <div className="text-xs text-slate-500">
                  {selectedPayslip.staff_code} • Period {selectedPayslip.payroll_month}/{selectedPayslip.payroll_year}
                </div>
              </div>
              <StatusBadge status={selectedPayslip.paid_status} />
            </div>
            <div className="divide-y divide-slate-200 rounded-lg border border-slate-200">
              <div className="flex justify-between px-4 py-2">
                <span className="text-slate-600">Basic Salary</span>
                <span className="font-medium">${selectedPayslip.basic_salary}</span>
              </div>
              <div className="flex justify-between px-4 py-2">
                <span className="text-slate-600">Allowances</span>
                <span className="font-medium">${selectedPayslip.allowances}</span>
              </div>
              <div className="flex justify-between px-4 py-2">
                <span className="text-slate-600">Overtime Pay</span>
                <span className="font-medium text-emerald-700">+${selectedPayslip.overtime_pay}</span>
              </div>
              <div className="flex justify-between px-4 py-2">
                <span className="text-slate-600">Absence / Other Deductions</span>
                <span className="font-medium text-rose-700">-${selectedPayslip.deductions}</span>
              </div>
              <div className="flex justify-between px-4 py-2">
                <span className="text-slate-600">Tax</span>
                <span className="font-medium text-rose-700">-${selectedPayslip.tax}</span>
              </div>
              <div className="flex justify-between bg-slate-50 px-4 py-3 font-bold text-slate-900">
                <span>Net Payable</span>
                <span>${selectedPayslip.net_salary}</span>
              </div>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

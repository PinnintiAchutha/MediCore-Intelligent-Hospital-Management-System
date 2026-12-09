import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CalendarDays, Clock, DollarSign, Users } from "lucide-react";
import { api } from "../../../api/client";
import { ChartCard } from "../../../components/ChartCard";
import { DataTable, type Column } from "../../../components/DataTable";
import { StatCard } from "../../../components/StatCard";
import { StatusBadge } from "../../../components/StatusBadge";
import { extractResults, formatCurrency, PIE_COLORS, type RoleDashboardProps } from "./dashboardUtils";

interface StaffRow {
  id: string;
  employee_code: string;
  user_name?: string;
  designation: string;
  department_name?: string;
  employment_type: string;
}

interface ShiftRow {
  id: string;
  staff_name?: string;
  shift_name: string;
  shift_date: string;
  start_time: string;
  end_time: string;
  ward_or_dept: string;
}

interface AttendanceRow {
  id: string;
  staff_name?: string;
  date: string;
  status: string;
  hours_worked?: string | number;
}

interface PayrollRunRow {
  id: string;
  payroll_month: number;
  payroll_year: number;
  status: string;
  total_gross: string | number;
  total_net: string | number;
  payslip_count?: number;
}

export const HrDashboard: React.FC<RoleDashboardProps> = ({ onRefresh }) => {
  const [staff, setStaff] = useState<StaffRow[]>([]);
  const [shifts, setShifts] = useState<ShiftRow[]>([]);
  const [attendance, setAttendance] = useState<AttendanceRow[]>([]);
  const [payrollRuns, setPayrollRuns] = useState<PayrollRunRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadHrData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sRes, shRes, attRes, prRes] = await Promise.all([
        api.get("/hr/staff/").catch(() => ({ data: { results: [] } })),
        api.get("/hr/shifts/").catch(() => ({ data: { results: [] } })),
        api.get("/hr/attendance/").catch(() => ({ data: { results: [] } })),
        api.get("/hr/payroll-runs/").catch(() => ({ data: { results: [] } })),
      ]);
      setStaff(extractResults<StaffRow>(sRes.data));
      setShifts(extractResults<ShiftRow>(shRes.data));
      setAttendance(extractResults<AttendanceRow>(attRes.data));
      setPayrollRuns(extractResults<PayrollRunRow>(prRes.data));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadHrData();
  }, [loadHrData]);

  const handlePayrollAction = async (id: string, action: "generate_payslips" | "approve_and_pay") => {
    setBusyId(id);
    setError(null);
    try {
      await api.post(`/hr/payroll-runs/${id}/${action}/`, {});
      await loadHrData();
      onRefresh();
    } catch {
      setError(`Could not execute ${action.replace(/_/g, " ")} on payroll run.`);
    } finally {
      setBusyId(null);
    }
  };

  const todayStr = new Date().toISOString().slice(0, 10);
  const todayAttendance = attendance.filter((a) => a.date === todayStr);
  const presentToday = (todayAttendance.length > 0 ? todayAttendance : attendance).filter((a) =>
    ["PRESENT", "LATE", "HALF_DAY"].includes((a.status || "").toUpperCase())
  );
  const todayShifts = shifts.filter((s) => s.shift_date === todayStr);
  const latestPayroll = payrollRuns[0];

  const deptHeadcountData = Object.entries(
    staff.reduce<Record<string, number>>((acc, s) => {
      const dept = s.department_name || "General";
      acc[dept] = (acc[dept] || 0) + 1;
      return acc;
    }, {})
  ).map(([department, headcount]) => ({ department, headcount }));

  const attendancePieData = Object.entries(
    attendance.reduce<Record<string, number>>((acc, a) => {
      const st = a.status || "UNKNOWN";
      acc[st] = (acc[st] || 0) + 1;
      return acc;
    }, {})
  ).map(([status, count]) => ({ status, count }));

  const attendanceColumns: Column<AttendanceRow>[] = [
    {
      key: "staff_name",
      header: "Staff Member",
      render: (r) => <span className="font-semibold text-slate-900">{r.staff_name || "Staff"}</span>,
    },
    { key: "date", header: "Date" },
    { key: "hours_worked", header: "Hours" },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
  ];

  const payrollColumns: Column<PayrollRunRow>[] = [
    {
      key: "period",
      header: "Period",
      render: (r) => (
        <span className="font-semibold text-slate-900">
          {String(r.payroll_month).padStart(2, "0")}/{r.payroll_year}
        </span>
      ),
    },
    { key: "payslip_count", header: "Payslips", render: (r) => r.payslip_count ?? 0 },
    { key: "total_gross", header: "Gross", render: (r) => formatCurrency(r.total_gross) },
    { key: "total_net", header: "Net", render: (r) => formatCurrency(r.total_net) },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions",
      header: "Payroll Workflow",
      render: (r) => (
        <div className="flex gap-1.5">
          {r.status === "DRAFT" && (
            <button
              type="button"
              disabled={busyId === r.id}
              onClick={() => handlePayrollAction(r.id, "generate_payslips")}
              className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
            >
              Generate Payslips
            </button>
          )}
          {r.status === "PROCESSED" && (
            <button
              type="button"
              disabled={busyId === r.id}
              onClick={() => handlePayrollAction(r.id, "approve_and_pay")}
              className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
            >
              Approve & Pay
            </button>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Workforce Summary Strip */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Workforce Headcount"
          value={staff.length}
          subtitle="Active staff profiles"
          accent="blue"
          icon={<Users className="h-5 w-5" />}
        />
        <StatCard
          title="Attendance Today"
          value={presentToday.length}
          subtitle={`${todayAttendance.length || attendance.length} logged records`}
          accent="teal"
          icon={<Clock className="h-5 w-5" />}
        />
        <StatCard
          title="Shifts Scheduled"
          value={todayShifts.length > 0 ? todayShifts.length : shifts.length}
          subtitle={todayShifts.length > 0 ? "Rostered for today" : "Active shift assignments"}
          accent="amber"
          icon={<CalendarDays className="h-5 w-5" />}
        />
        <StatCard
          title="Latest Payroll Run"
          value={latestPayroll ? formatCurrency(latestPayroll.total_net) : "$0.00"}
          subtitle={
            latestPayroll
              ? `${String(latestPayroll.payroll_month).padStart(2, "0")}/${latestPayroll.payroll_year} • ${latestPayroll.status}`
              : "No payroll runs yet"
          }
          accent="emerald"
          icon={<DollarSign className="h-5 w-5" />}
        />
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-700">
          {error}
        </div>
      )}

      {/* Charts */}
      <div className="grid gap-6 lg:grid-cols-2">
        <ChartCard
          title="Workforce Headcount by Department"
          subtitle="Active employee distribution"
          rightSlot={
            <Link to="/hr" className="text-xs font-semibold text-medicore-600 hover:underline">
              Open HR Console
            </Link>
          }
        >
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={deptHeadcountData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="department" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="headcount" name="Staff Count" fill="#1d6fe8" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Attendance Breakdown" subtitle="Present, late, half-day, and leave distribution">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={attendancePieData}
                dataKey="count"
                nameKey="status"
                cx="50%"
                cy="50%"
                outerRadius={88}
                label
              >
                {attendancePieData.map((_, i) => (
                  <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Attendance & Payroll Tables */}
      <div className="grid gap-6 lg:grid-cols-2">
        <DataTable
          title="Attendance Logs"
          loading={loading}
          data={(todayAttendance.length > 0 ? todayAttendance : attendance).slice(0, 8)}
          columns={attendanceColumns}
          emptyMessage="No attendance records logged."
        />
        <DataTable
          title="Monthly Payroll Runs"
          loading={loading}
          data={payrollRuns}
          columns={payrollColumns}
          emptyMessage="No payroll runs found."
        />
      </div>
    </div>
  );
};

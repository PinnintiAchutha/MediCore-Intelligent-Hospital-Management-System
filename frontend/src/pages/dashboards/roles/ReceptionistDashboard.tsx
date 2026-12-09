import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { CalendarClock, Search, UserPlus } from "lucide-react";
import { api } from "../../../api/client";
import { ChartCard } from "../../../components/ChartCard";
import { DataTable, type Column } from "../../../components/DataTable";
import { StatusBadge } from "../../../components/StatusBadge";
import { extractResults, PIE_COLORS, type RoleDashboardProps } from "./dashboardUtils";

interface AppointmentRow {
  id: string;
  appointment_number: string;
  patient_name?: string;
  doctor_name?: string;
  scheduled_date: string;
  scheduled_time: string;
  visit_type: string;
  status: string;
}

interface PatientRow {
  id: string;
  mrn: string;
  first_name: string;
  last_name: string;
  phone: string;
  email: string;
  blood_group: string;
  gender: string;
}

export const ReceptionistDashboard: React.FC<RoleDashboardProps> = ({ dashboardData, onRefresh }) => {
  const [appointments, setAppointments] = useState<AppointmentRow[]>([]);
  const [patients, setPatients] = useState<PatientRow[]>([]);
  const [patientSearch, setPatientSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadFrontDeskData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [apptRes, patRes] = await Promise.all([
        api.get("/appointments/appointments/").catch(() => ({ data: { results: [] } })),
        api
          .get("/patients/patients/", { params: patientSearch ? { search: patientSearch } : undefined })
          .catch(() => ({ data: { results: [] } })),
      ]);
      setAppointments(extractResults<AppointmentRow>(apptRes.data));
      setPatients(extractResults<PatientRow>(patRes.data));
    } finally {
      setLoading(false);
    }
  }, [patientSearch]);

  useEffect(() => {
    loadFrontDeskData();
  }, [loadFrontDeskData]);

  const handleCheckIn = async (id: string) => {
    setBusyId(id);
    setError(null);
    try {
      await api.post(`/appointments/appointments/${id}/check_in/`, {});
      await loadFrontDeskData();
      onRefresh();
    } catch {
      setError("Unable to check in patient appointment.");
    } finally {
      setBusyId(null);
    }
  };

  const statusBreakdown =
    (dashboardData.appointment_status_breakdown || []).some((x) => x.count > 0)
      ? dashboardData.appointment_status_breakdown.filter((x) => x.count > 0)
      : Object.entries(
          appointments.reduce<Record<string, number>>((acc, a) => {
            const st = a.status || "SCHEDULED";
            acc[st] = (acc[st] || 0) + 1;
            return acc;
          }, {})
        ).map(([status, count]) => ({ status, count }));

  const checkInQueue = appointments.filter((a) =>
    ["SCHEDULED", "CHECKED_IN"].includes((a.status || "").toUpperCase())
  );

  const queueColumns: Column<AppointmentRow>[] = [
    { key: "appointment_number", header: "Appt #" },
    {
      key: "patient_name",
      header: "Patient",
      render: (r) => <span className="font-semibold text-slate-900">{r.patient_name || "Patient"}</span>,
    },
    { key: "doctor_name", header: "Doctor" },
    {
      key: "slot",
      header: "Time",
      render: (r) => `${r.scheduled_date || ""} ${r.scheduled_time || ""}`,
    },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "action",
      header: "Front Desk",
      render: (r) =>
        r.status === "SCHEDULED" ? (
          <button
            type="button"
            disabled={busyId === r.id}
            onClick={() => handleCheckIn(r.id)}
            className="rounded bg-indigo-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {busyId === r.id ? "Checking In..." : "Check In"}
          </button>
        ) : (
          <StatusBadge status={r.status} />
        ),
    },
  ];

  const patientColumns: Column<PatientRow>[] = [
    { key: "mrn", header: "MRN" },
    {
      key: "full_name",
      header: "Patient",
      render: (r) => (
        <div>
          <div className="font-semibold text-slate-900">
            {r.first_name} {r.last_name}
          </div>
          <div className="text-xs text-slate-500">{r.email || r.phone}</div>
        </div>
      ),
    },
    { key: "phone", header: "Phone" },
    { key: "blood_group", header: "Blood" },
    { key: "gender", header: "Gender", render: (r) => <StatusBadge status={r.gender || "UNKNOWN"} /> },
  ];

  return (
    <div className="space-y-6">
      {/* Quick Front-Desk Actions */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
          <CalendarClock className="h-4 w-4 text-medicore-600" />
          <span>Front-Desk Operations ({checkInQueue.length} active check-ins)</span>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/patients"
            className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-medicore-700"
          >
            <UserPlus className="h-3.5 w-3.5" /> Register Patient
          </Link>
          <Link
            to="/appointments"
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Book Appointment
          </Link>
          <Link
            to="/billing"
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Counter Billing
          </Link>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-700">
          {error}
        </div>
      )}

      {/* Check-in Queue & Appointment Status Pie Chart */}
      <div className="grid gap-6 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <DataTable
            title="Check-In & Waiting Room Queue"
            loading={loading}
            data={checkInQueue.length > 0 ? checkInQueue : appointments.slice(0, 8)}
            columns={queueColumns}
            emptyMessage="No scheduled appointments waiting for check-in."
          />
        </div>

        <ChartCard title="Appointment Status Breakdown" subtitle="Lifecycle distribution">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={statusBreakdown}
                dataKey="count"
                nameKey="status"
                cx="50%"
                cy="50%"
                outerRadius={88}
                label
              >
                {statusBreakdown.map((_, idx) => (
                  <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Quick Patient Search */}
      <DataTable
        title="Quick Patient Directory Search"
        loading={loading}
        data={patients.slice(0, 10)}
        columns={patientColumns}
        search={patientSearch}
        onSearchChange={setPatientSearch}
        emptyMessage="No matching patients found."
        actions={
          <div className="inline-flex items-center gap-1.5 text-xs text-slate-500">
            <Search className="h-3.5 w-3.5" /> Search by MRN, name, or phone
          </div>
        }
      />
    </div>
  );
};

import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CalendarCheck, ClipboardList, FlaskConical, HeartPulse, Stethoscope } from "lucide-react";
import { api } from "../../../api/client";
import { ChartCard } from "../../../components/ChartCard";
import { DataTable, type Column } from "../../../components/DataTable";
import { StatCard } from "../../../components/StatCard";
import { StatusBadge } from "../../../components/StatusBadge";
import { extractResults, type RoleDashboardProps } from "./dashboardUtils";

interface DoctorPortalSummary {
  doctor?: {
    doctor_name?: string;
    specialization?: string;
    department_name?: string;
    availability_status?: string;
  };
  appointments_today?: {
    total?: number;
    scheduled?: number;
    checked_in?: number;
    in_progress?: number;
    completed?: number;
  };
  opd_queue_count?: number;
  active_ipd_patients?: number;
  active_emergency_cases?: number;
  schedules_today?: Array<{
    id: string;
    start_time: string;
    end_time: string;
    room_number?: string;
  }>;
}

interface AppointmentRow {
  id: string;
  appointment_number: string;
  patient_name?: string;
  doctor_name?: string;
  scheduled_date: string;
  scheduled_time: string;
  visit_type: string;
  status: string;
  noshow_risk_score?: number | null;
}

interface LabOrderRow {
  id: string;
  order_number: string;
  patient_name?: string;
  test_name?: string;
  priority: string;
  status: string;
  sample_barcode?: string;
}

export const DoctorDashboard: React.FC<RoleDashboardProps> = ({ dashboardData, onRefresh }) => {
  const [portal, setPortal] = useState<DoctorPortalSummary | null>(null);
  const [appointments, setAppointments] = useState<AppointmentRow[]>([]);
  const [labOrders, setLabOrders] = useState<LabOrderRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadClinicalData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [portalRes, apptsRes, labsRes] = await Promise.all([
        api.get("/doctors/doctors/portal_summary/").catch(() => ({ data: null })),
        api.get("/appointments/appointments/").catch(() => ({ data: { results: [] } })),
        api.get("/laboratory/orders/").catch(() => ({ data: { results: [] } })),
      ]);
      setPortal(portalRes.data && typeof portalRes.data === "object" ? (portalRes.data as DoctorPortalSummary) : null);
      setAppointments(extractResults<AppointmentRow>(apptsRes.data));
      setLabOrders(extractResults<LabOrderRow>(labsRes.data));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadClinicalData();
  }, [loadClinicalData]);

  const runApptAction = async (id: string, action: "check_in" | "start" | "complete") => {
    setBusyId(id);
    setError(null);
    try {
      await api.post(`/appointments/appointments/${id}/${action}/`, {});
      await loadClinicalData();
      onRefresh();
    } catch {
      setError(`Could not execute ${action.replace("_", " ")} on appointment.`);
    } finally {
      setBusyId(null);
    }
  };

  const verifyLab = async (id: string) => {
    setBusyId(id);
    setError(null);
    try {
      await api.post(`/laboratory/orders/${id}/verify/`, {});
      await loadClinicalData();
      onRefresh();
    } catch {
      setError("Failed to verify lab result.");
    } finally {
      setBusyId(null);
    }
  };

  const apptsToday = portal?.appointments_today || {};
  const clin = dashboardData.summary?.clinical || {};

  const workloadChartData =
    (dashboardData.department_workload || []).length > 0
      ? dashboardData.department_workload.map((d) => ({
          name: d.department,
          OPD: Number((d as Record<string, unknown>).opd_visits ?? d.visits ?? 0),
          IPD: Number((d as Record<string, unknown>).ipd_admissions ?? d.active_admissions ?? 0),
          Appointments: Number((d as Record<string, unknown>).appointments ?? 0),
        }))
      : [
          {
            name: "Today's Queue",
            Scheduled: Number(apptsToday.scheduled ?? 0),
            CheckedIn: Number(apptsToday.checked_in ?? 0),
            InProgress: Number(apptsToday.in_progress ?? 0),
            Completed: Number(apptsToday.completed ?? 0),
          },
        ];

  const consultationQueue = appointments.filter((a) =>
    ["SCHEDULED", "CHECKED_IN", "IN_PROGRESS"].includes((a.status || "").toUpperCase())
  );

  const pendingLabReviews = labOrders.filter(
    (l) => !["VERIFIED", "CANCELLED"].includes((l.status || "").toUpperCase())
  );

  const apptColumns: Column<AppointmentRow>[] = [
    { key: "appointment_number", header: "Appt #" },
    {
      key: "patient_name",
      header: "Patient",
      render: (r) => <span className="font-semibold text-slate-900">{r.patient_name || "Patient"}</span>,
    },
    {
      key: "slot",
      header: "Slot",
      render: (r) => `${r.scheduled_date || ""} ${r.scheduled_time || ""}`,
    },
    { key: "visit_type", header: "Type" },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions",
      header: "Consultation Workflow",
      render: (r) => (
        <div className="flex flex-wrap gap-1.5">
          {r.status === "SCHEDULED" && (
            <button
              type="button"
              disabled={busyId === r.id}
              onClick={() => runApptAction(r.id, "check_in")}
              className="rounded bg-indigo-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              Check In
            </button>
          )}
          {r.status === "CHECKED_IN" && (
            <button
              type="button"
              disabled={busyId === r.id}
              onClick={() => runApptAction(r.id, "start")}
              className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
            >
              Start
            </button>
          )}
          {r.status === "IN_PROGRESS" && (
            <button
              type="button"
              disabled={busyId === r.id}
              onClick={() => runApptAction(r.id, "complete")}
              className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
            >
              Complete
            </button>
          )}
        </div>
      ),
    },
  ];

  const labColumns: Column<LabOrderRow>[] = [
    { key: "order_number", header: "Lab #" },
    { key: "patient_name", header: "Patient" },
    { key: "test_name", header: "Test" },
    { key: "priority", header: "Priority", render: (r) => <StatusBadge status={r.priority || "ROUTINE"} /> },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions",
      header: "Review",
      render: (r) =>
        r.status === "COMPLETED" ? (
          <button
            type="button"
            disabled={busyId === r.id}
            onClick={() => verifyLab(r.id)}
            className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
          >
            Verify
          </button>
        ) : (
          <Link to="/laboratory" className="text-xs font-semibold text-medicore-600 hover:underline">
            Open Lab
          </Link>
        ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Clinician Header & Navigation */}
      <div className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-medicore-50 text-medicore-600">
            <Stethoscope className="h-5 w-5" />
          </div>
          <div>
            <div className="text-sm font-semibold text-slate-900">
              {portal?.doctor?.doctor_name || "Attending Physician Workspace"}
            </div>
            <div className="text-xs text-slate-500">
              {portal?.doctor?.specialization || "Clinical Practice"}
              {portal?.doctor?.department_name ? ` • ${portal.doctor.department_name}` : ""}
              {portal?.schedules_today && portal.schedules_today.length > 0
                ? ` • Room ${portal.schedules_today[0].room_number || "OPD"} (${portal.schedules_today[0].start_time}-${portal.schedules_today[0].end_time})`
                : ""}
            </div>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Link
            to="/emr"
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            EMR & Vitals
          </Link>
          <Link
            to="/encounters"
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            OPD / IPD Rounds
          </Link>
          <Link
            to="/surgery"
            className="rounded-lg bg-medicore-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-medicore-700"
          >
            OR Schedule
          </Link>
        </div>
      </div>

      {/* Portal Summary KPIs */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Today's Appointments"
          value={Number(apptsToday.total ?? consultationQueue.length)}
          subtitle={`${Number(apptsToday.checked_in ?? 0)} checked in • ${Number(apptsToday.in_progress ?? 0)} in progress`}
          accent="blue"
          icon={<CalendarCheck className="h-5 w-5" />}
        />
        <StatCard
          title="OPD Queue"
          value={Number(portal?.opd_queue_count ?? clin.opd_visits_today ?? 0)}
          subtitle="Waiting / in consultation"
          accent="teal"
          icon={<ClipboardList className="h-5 w-5" />}
        />
        <StatCard
          title="Active IPD & ER"
          value={Number(portal?.active_ipd_patients ?? clin.ipd_active ?? 0)}
          subtitle={`${Number(portal?.active_emergency_cases ?? clin.er_active ?? 0)} active ER cases`}
          accent="rose"
          icon={<HeartPulse className="h-5 w-5" />}
        />
        <StatCard
          title="Pending Lab Reviews"
          value={pendingLabReviews.length}
          subtitle="Awaiting result or verification"
          accent="amber"
          icon={<FlaskConical className="h-5 w-5" />}
        />
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-700">
          {error}
        </div>
      )}

      {/* Consultation Queue + Clinical Workload Chart */}
      <div className="grid gap-6 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <DataTable
            title="Active Consultation Queue"
            loading={loading}
            data={consultationQueue.length > 0 ? consultationQueue : appointments.slice(0, 8)}
            columns={apptColumns}
            emptyMessage="No consultations currently in queue."
            actions={
              <Link to="/appointments" className="text-xs font-semibold text-medicore-600 hover:underline">
                Full Schedule
              </Link>
            }
          />
        </div>

        <ChartCard title="Clinical Workload Distribution" subtitle="Department & encounter load">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={workloadChartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              {(dashboardData.department_workload || []).length > 0 ? (
                <>
                  <Bar dataKey="OPD" fill="#1d6fe8" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="IPD" fill="#0d9488" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Appointments" fill="#d97706" radius={[4, 4, 0, 0]} />
                </>
              ) : (
                <>
                  <Bar dataKey="Scheduled" fill="#1d6fe8" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="CheckedIn" fill="#6366f1" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="InProgress" fill="#0d9488" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Completed" fill="#059669" radius={[4, 4, 0, 0]} />
                </>
              )}
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Pending Lab Reviews */}
      <DataTable
        title="Pending Diagnostic Lab Reviews"
        loading={loading}
        data={pendingLabReviews.slice(0, 10)}
        columns={labColumns}
        emptyMessage="All laboratory orders have been verified."
      />
    </div>
  );
};

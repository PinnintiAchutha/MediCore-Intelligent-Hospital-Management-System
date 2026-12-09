import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CalendarClock, CreditCard, FlaskConical, HeartPulse, Pill, User } from "lucide-react";
import { api } from "../../../api/client";
import { ChartCard } from "../../../components/ChartCard";
import { DataTable, type Column } from "../../../components/DataTable";
import { StatCard } from "../../../components/StatCard";
import { StatusBadge } from "../../../components/StatusBadge";
import { extractResults, formatCurrency, type RoleDashboardProps } from "./dashboardUtils";

interface PatientPortalSummary {
  patient?: {
    mrn?: string;
    first_name?: string;
    last_name?: string;
    full_name?: string;
    blood_group?: string;
    date_of_birth?: string;
  };
  upcoming_appointments?: Array<{
    id: string;
    appointment_number: string;
    status: string;
    date?: string | null;
    start_time?: string | null;
    doctor_name?: string;
    department_name?: string;
    reason?: string;
  }>;
  recent_vitals?: Array<{
    id: string;
    temperature_c?: number | string | null;
    heart_rate_bpm?: number | null;
    systolic_bp?: number | null;
    diastolic_bp?: number | null;
    spo2_pct?: number | null;
    recorded_at?: string;
    is_abnormal?: boolean;
  }>;
  active_prescriptions?: Array<{
    id: string;
    prescription_number: string;
    status: string;
    prescribed_at?: string | null;
    doctor_name?: string;
    notes?: string;
  }>;
  lab_orders?: Array<{
    id: string;
    order_number: string;
    status: string;
    priority?: string;
    test_name?: string;
    ordered_at?: string;
  }>;
  unpaid_invoices_count?: number;
}

interface InvoiceRow {
  id: string;
  invoice_number: string;
  encounter_type: string;
  total_amount: string | number;
  paid_amount: string | number;
  status: string;
  due_date?: string;
}

export const PatientDashboard: React.FC<RoleDashboardProps> = () => {
  const [portal, setPortal] = useState<PatientPortalSummary>({});
  const [invoices, setInvoices] = useState<InvoiceRow[]>([]);
  const [loading, setLoading] = useState(true);

  const loadPortal = useCallback(async () => {
    setLoading(true);
    try {
      const [portalRes, invRes] = await Promise.all([
        api.get("/patients/patients/portal_summary/").catch(() => ({ data: {} })),
        api.get("/billing/invoices/").catch(() => ({ data: { results: [] } })),
      ]);
      setPortal((portalRes.data as PatientPortalSummary) || {});
      setInvoices(extractResults<InvoiceRow>(invRes.data));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadPortal();
  }, [loadPortal]);

  const patient = portal.patient;
  const upcomingAppointments = Array.isArray(portal.upcoming_appointments) ? portal.upcoming_appointments : [];
  const recentVitals = Array.isArray(portal.recent_vitals) ? portal.recent_vitals : [];
  const activePrescriptions = Array.isArray(portal.active_prescriptions) ? portal.active_prescriptions : [];
  const labOrders = Array.isArray(portal.lab_orders) ? portal.lab_orders : [];
  const unpaidInvoices = invoices.filter((i) =>
    ["ISSUED", "PARTIALLY_PAID", "OVERDUE"].includes((i.status || "").toUpperCase())
  );
  const unpaidCount = portal.unpaid_invoices_count ?? unpaidInvoices.length;
  const latestVital = recentVitals[0];

  const vitalsChartData = [...recentVitals]
    .reverse()
    .map((v, idx) => ({
      date: v.recorded_at ? String(v.recorded_at).slice(0, 10) : `Check ${idx + 1}`,
      heartRate: Number(v.heart_rate_bpm ?? 0),
      systolicBp: Number(v.systolic_bp ?? 0),
      spo2: Number(v.spo2_pct ?? 0),
    }));

  const apptColumns: Column<NonNullable<PatientPortalSummary["upcoming_appointments"]>[number]>[] = [
    { key: "appointment_number", header: "Appt #" },
    { key: "doctor_name", header: "Doctor" },
    { key: "department_name", header: "Department" },
    {
      key: "date",
      header: "Scheduled",
      render: (r) => `${r.date || "-"} ${r.start_time || ""}`.trim(),
    },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
  ];

  const rxColumns: Column<NonNullable<PatientPortalSummary["active_prescriptions"]>[number]>[] = [
    { key: "prescription_number", header: "Rx #" },
    { key: "doctor_name", header: "Prescribed By" },
    {
      key: "prescribed_at",
      header: "Date",
      render: (r) => (r.prescribed_at ? String(r.prescribed_at).slice(0, 10) : "-"),
    },
    { key: "notes", header: "Notes" },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
  ];

  const labColumns: Column<NonNullable<PatientPortalSummary["lab_orders"]>[number]>[] = [
    { key: "order_number", header: "Order #" },
    { key: "test_name", header: "Test" },
    { key: "priority", header: "Priority", render: (r) => <StatusBadge status={r.priority || "ROUTINE"} /> },
    {
      key: "ordered_at",
      header: "Ordered",
      render: (r) => (r.ordered_at ? String(r.ordered_at).slice(0, 10) : "-"),
    },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
  ];

  const invoiceColumns: Column<InvoiceRow>[] = [
    { key: "invoice_number", header: "Invoice #" },
    { key: "encounter_type", header: "Encounter" },
    { key: "total_amount", header: "Total", render: (r) => formatCurrency(r.total_amount) },
    {
      key: "balance",
      header: "Balance Due",
      render: (r) =>
        formatCurrency(Math.max(0, Number(r.total_amount ?? 0) - Number(r.paid_amount ?? 0))),
    },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
  ];

  return (
    <div className="space-y-6">
      {/* Patient Identity Banner */}
      <div className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-medicore-50 text-medicore-600">
            <User className="h-5 w-5" />
          </div>
          <div>
            <div className="text-sm font-semibold text-slate-900">
              {patient?.full_name ||
                (patient ? `${patient.first_name || ""} ${patient.last_name || ""}`.trim() : "") ||
                "My Personal Health Record"}
            </div>
            <div className="text-xs text-slate-500">
              {patient?.mrn ? `MRN: ${patient.mrn}` : "Patient Portal"}
              {patient?.blood_group ? ` • Blood Group: ${patient.blood_group}` : ""}
              {patient?.date_of_birth ? ` • DOB: ${patient.date_of_birth}` : ""}
            </div>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/appointments"
            className="rounded-lg bg-medicore-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-medicore-700"
          >
            Appointments
          </Link>
          <Link
            to="/emr"
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            My EMR & Vitals
          </Link>
          <Link
            to="/billing"
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            View Bills ({unpaidCount})
          </Link>
        </div>
      </div>

      {/* Patient Summary KPIs */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Upcoming Appointments"
          value={upcomingAppointments.length}
          subtitle="Scheduled visits"
          accent="blue"
          icon={<CalendarClock className="h-5 w-5" />}
        />
        <StatCard
          title="Latest Vitals"
          value={
            latestVital?.systolic_bp && latestVital?.diastolic_bp
              ? `${latestVital.systolic_bp}/${latestVital.diastolic_bp}`
              : latestVital?.heart_rate_bpm
                ? `${latestVital.heart_rate_bpm} bpm`
                : "—"
          }
          subtitle={
            latestVital
              ? `HR: ${latestVital.heart_rate_bpm ?? "-"} bpm • SpO2: ${latestVital.spo2_pct ?? "-"}%`
              : "No recent vitals recorded"
          }
          accent="teal"
          icon={<HeartPulse className="h-5 w-5" />}
        />
        <StatCard
          title="Active Prescriptions"
          value={activePrescriptions.length}
          subtitle={`${labOrders.length} recent lab orders`}
          accent="emerald"
          icon={<Pill className="h-5 w-5" />}
        />
        <StatCard
          title="Unpaid Invoices"
          value={unpaidCount}
          subtitle="Pending patient balance"
          accent={unpaidCount > 0 ? "amber" : "emerald"}
          icon={<CreditCard className="h-5 w-5" />}
        />
      </div>

      {/* Vitals Trend + Upcoming Appointments */}
      <div className="grid gap-6 lg:grid-cols-2">
        <ChartCard title="Recent Vitals Trend" subtitle="Blood pressure, heart rate, and SpO2 history">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={vitalsChartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="systolicBp" name="Systolic BP" stroke="#1d6fe8" strokeWidth={2} />
              <Line type="monotone" dataKey="heartRate" name="Heart Rate" stroke="#e11d48" strokeWidth={2} />
              <Line type="monotone" dataKey="spo2" name="SpO2 (%)" stroke="#0d9488" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>

        <DataTable
          title="Upcoming Appointments"
          loading={loading}
          data={upcomingAppointments}
          columns={apptColumns}
          emptyMessage="You have no upcoming scheduled appointments."
        />
      </div>

      {/* Prescriptions, Lab Orders, and Unpaid Invoices */}
      <div className="grid gap-6 lg:grid-cols-2">
        <DataTable
          title="Active Prescriptions"
          loading={loading}
          data={activePrescriptions}
          columns={rxColumns}
          emptyMessage="No active pending prescriptions."
        />
        <DataTable
          title="Recent Laboratory Orders"
          loading={loading}
          data={labOrders}
          columns={labColumns}
          emptyMessage="No laboratory orders on record."
          actions={
            <Link to="/laboratory" className="inline-flex items-center gap-1 text-xs font-semibold text-medicore-600 hover:underline">
              <FlaskConical className="h-3.5 w-3.5" /> Lab Reports
            </Link>
          }
        />
      </div>

      <DataTable
        title={`Unpaid Invoices (${unpaidCount})`}
        loading={loading}
        data={unpaidInvoices}
        columns={invoiceColumns}
        emptyMessage={
          unpaidCount > 0
            ? `${unpaidCount} unpaid invoice(s) on your account — open Billing to review.`
            : "All invoices are paid."
        }
      />
    </div>
  );
};

import React, { useEffect, useState } from "react";
import { CalendarCheck, CreditCard, Download, FileText, FlaskConical, Pill } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { PageHeader } from "../../components/PageHeader";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";
import { Tabs } from "../../components/Tabs";

export const PatientPortalPage: React.FC = () => {
  const [tab, setTab] = useState<"appointments" | "prescriptions" | "labs" | "invoices" | "vitals">("appointments");
  const [summary, setSummary] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadPortal = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get("/patients/patients/portal_summary/");
      setSummary(res.data);
    } catch {
      setError("No linked patient profile found for this account, or portal summary unavailable.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPortal();
  }, []);

  const patient = (summary?.patient || {}) as Record<string, unknown>;
  const appointments = (summary?.upcoming_appointments || []) as Array<Record<string, unknown>>;
  const vitals = (summary?.recent_vitals || []) as Array<Record<string, unknown>>;
  const prescriptions = (summary?.active_prescriptions || []) as Array<Record<string, unknown>>;
  const labOrders = (summary?.lab_orders || []) as Array<Record<string, unknown>>;
  const invoices = (summary?.invoices || []) as Array<Record<string, unknown>>;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Patient Self-Service Health Portal"
        subtitle={
          patient.mrn
            ? `MRN: ${String(patient.mrn)} | ${String(patient.first_name || "")} ${String(patient.last_name || "")}`
            : "Access your personal clinical records, appointments, diagnostics, and billing"
        }
        actions={
          <button
            type="button"
            onClick={loadPortal}
            className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700"
          >
            Refresh Portal
          </button>
        }
      />

      {error && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">{error}</div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard title="Upcoming Appointments" value={appointments.length} accent="blue" icon={<CalendarCheck className="h-5 w-5" />} />
        <StatCard title="Active Prescriptions" value={prescriptions.length} accent="teal" icon={<Pill className="h-5 w-5" />} />
        <StatCard title="Lab Orders" value={labOrders.length} accent="emerald" icon={<FlaskConical className="h-5 w-5" />} />
        <StatCard
          title="Unpaid Invoices"
          value={Number(summary?.unpaid_invoices_count ?? 0)}
          accent="amber"
          icon={<CreditCard className="h-5 w-5" />}
        />
      </div>

      <Tabs
        activeKey={tab}
        onChange={(k) => setTab(k as "appointments" | "prescriptions" | "labs" | "invoices" | "vitals")}
        tabs={[
          { key: "appointments", label: "Appointments", badge: appointments.length },
          { key: "prescriptions", label: "Prescriptions", badge: prescriptions.length },
          { key: "labs", label: "Lab Reports", badge: labOrders.length },
          { key: "vitals", label: "Recent Vitals", badge: vitals.length },
          { key: "invoices", label: "Billing", badge: invoices.length },
        ]}
      />

      {tab === "appointments" && (
        <DataTable
          title="My Upcoming Appointments"
          loading={loading}
          data={appointments}
          columns={[
            { key: "appointment_number", header: "Appt #" },
            { key: "scheduled_date", header: "Date" },
            { key: "scheduled_time", header: "Time" },
            { key: "visit_type", header: "Type" },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
          ]}
        />
      )}

      {tab === "prescriptions" && (
        <DataTable
          title="My Prescriptions"
          loading={loading}
          data={prescriptions}
          columns={[
            { key: "prescription_number", header: "Rx #" },
            { key: "prescribed_at", header: "Date" },
            { key: "notes", header: "Instructions" },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
          ]}
        />
      )}

      {tab === "labs" && (
        <DataTable
          title="My Laboratory Orders & Reports"
          loading={loading}
          data={labOrders}
          columns={[
            { key: "order_number", header: "Lab #" },
            { key: "priority", header: "Priority", render: (r) => <StatusBadge status={String(r.priority)} /> },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
            {
              key: "report",
              header: "Download",
              render: (r) =>
                r.status === "COMPLETED" || r.status === "VERIFIED" ? (
                  <a
                    href={`/api/v1/laboratory/orders/${r.id}/download_report/`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700"
                  >
                    <Download className="h-3.5 w-3.5" /> PDF Report
                  </a>
                ) : (
                  <span className="text-xs text-slate-400">Pending</span>
                ),
            },
          ]}
        />
      )}

      {tab === "vitals" && (
        <DataTable
          title="My Recorded Vitals"
          loading={loading}
          data={vitals}
          columns={[
            { key: "temperature_c", header: "Temp (°C)" },
            { key: "heart_rate_bpm", header: "HR (bpm)" },
            { key: "systolic_bp", header: "Systolic BP" },
            { key: "diastolic_bp", header: "Diastolic BP" },
            { key: "spo2_pct", header: "SpO2 (%)" },
            { key: "is_abnormal", header: "Alert", render: (r) => <StatusBadge status={r.is_abnormal ? "CRITICAL" : "ACTIVE"} /> },
          ]}
        />
      )}

      {tab === "invoices" && (
        <DataTable
          title="My Invoices & Receipts"
          loading={loading}
          data={invoices}
          columns={[
            { key: "invoice_number", header: "Invoice #" },
            { key: "total_amount", header: "Total ($)" },
            { key: "paid_amount", header: "Paid ($)" },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
            {
              key: "receipt",
              header: "Receipt",
              render: (r) => (
                <a
                  href={`/api/v1/billing/invoices/${r.id}/download_receipt/`}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs"
                >
                  <FileText className="h-3.5 w-3.5" /> PDF
                </a>
              ),
            },
          ]}
        />
      )}
    </div>
  );
};

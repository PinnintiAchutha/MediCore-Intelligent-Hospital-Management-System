import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { StatusBadge } from "../../components/StatusBadge";

interface RadiologyOrder {
  id: string;
  order_number: string;
  patient_name: string;
  modality: string;
  body_part: string;
  clinical_indication?: string;
  priority: string;
  status: string;
  scheduled_at?: string | null;
}

interface ImagingRecord {
  id: string;
  order_number?: string;
  modality?: string;
  body_part?: string;
  study_uid: string;
  findings?: string;
  impression: string;
  radiologist_name?: string;
  is_critical: boolean;
}

interface PatientOption {
  id: string;
  mrn: string;
  first_name: string;
  last_name: string;
}

const MODALITIES = ["XRAY", "CT", "MRI", "ULTRASOUND", "MAMMOGRAPHY", "PET"] as const;
const PRIORITIES = ["ROUTINE", "URGENT", "STAT"] as const;
const STATUSES = ["ORDERED", "SCHEDULED", "COMPLETED", "REPORTED", "CANCELLED"] as const;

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

function defaultLocalDateTime(): string {
  const d = new Date(Date.now() + 3600000);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export const RadiologyPage: React.FC = () => {
  const [orders, setOrders] = useState<RadiologyOrder[]>([]);
  const [records, setRecords] = useState<ImagingRecord[]>([]);
  const [patients, setPatients] = useState<PatientOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalError, setModalError] = useState<string | null>(null);

  // Search & filters
  const [orderSearch, setOrderSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [modalityFilter, setModalityFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [recordSearch, setRecordSearch] = useState("");
  const [criticalOnly, setCriticalOnly] = useState(false);

  // Modals
  const [createOpen, setCreateOpen] = useState(false);
  const [scheduleOrder, setScheduleOrder] = useState<RadiologyOrder | null>(null);
  const [completeOrder, setCompleteOrder] = useState<RadiologyOrder | null>(null);
  const [finalizeOrder, setFinalizeOrder] = useState<RadiologyOrder | null>(null);

  const [createForm, setCreateForm] = useState({
    patient: "",
    modality: "XRAY",
    body_part: "",
    priority: "ROUTINE",
    clinical_indication: "",
  });

  const [scheduledAtLocal, setScheduledAtLocal] = useState(defaultLocalDateTime());
  const [completeForm, setCompleteForm] = useState({ study_uid: "", findings: "" });
  const [reportForm, setReportForm] = useState({
    findings: "",
    impression: "",
    is_critical: false,
  });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const orderParams: Record<string, string> = {};
      if (orderSearch) orderParams.search = orderSearch;
      if (statusFilter) orderParams.status = statusFilter;
      if (modalityFilter) orderParams.modality = modalityFilter;
      if (priorityFilter) orderParams.priority = priorityFilter;

      const recParams: Record<string, string> = {};
      if (recordSearch) recParams.search = recordSearch;
      if (criticalOnly) recParams.is_critical = "true";

      const [o, r, pts] = await Promise.all([
        api.get("/radiology/orders/", { params: orderParams }),
        api.get("/radiology/records/", { params: recParams }),
        api.get("/patients/patients/?page_size=100").catch(() => ({ data: { results: [] } })),
      ]);
      setOrders(o.data.results ?? []);
      setRecords(r.data.results ?? []);
      setPatients(pts.data.results ?? []);
    } catch {
      setError("Failed to load radiology data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [orderSearch, statusFilter, modalityFilter, priorityFilter, recordSearch, criticalOnly]);

  const handleCreateOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await api.post("/radiology/orders/", createForm);
      setCreateOpen(false);
      setCreateForm({
        patient: "",
        modality: "XRAY",
        body_part: "",
        priority: "ROUTINE",
        clinical_indication: "",
      });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to create radiology order."));
    }
  };

  const handleSchedule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!scheduleOrder) return;
    setModalError(null);
    try {
      const iso = new Date(scheduledAtLocal).toISOString();
      await api.post(`/radiology/orders/${scheduleOrder.id}/schedule/`, { scheduled_at: iso });
      setScheduleOrder(null);
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to schedule imaging scan."));
    }
  };

  const handleCompleteScan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!completeOrder) return;
    setModalError(null);
    try {
      const payload: Record<string, string> = {};
      if (completeForm.study_uid.trim()) payload.study_uid = completeForm.study_uid.trim();
      if (completeForm.findings.trim()) payload.findings = completeForm.findings.trim();
      await api.post(`/radiology/orders/${completeOrder.id}/complete_imaging/`, payload);
      setCompleteOrder(null);
      setCompleteForm({ study_uid: "", findings: "" });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to complete imaging scan."));
    }
  };

  const handleFinalizeReport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!finalizeOrder) return;
    setModalError(null);
    try {
      await api.post(`/radiology/orders/${finalizeOrder.id}/finalize_report/`, {
        findings: reportForm.findings,
        impression: reportForm.impression,
        is_critical: reportForm.is_critical,
      });
      setFinalizeOrder(null);
      setReportForm({ findings: "", impression: "", is_critical: false });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to finalize radiology report."));
    }
  };

  return (
    <div className="space-y-6">
      <DataTable
        title="Radiology & Diagnostic Imaging Orders"
        loading={loading}
        error={error}
        data={orders}
        search={orderSearch}
        onSearchChange={setOrderSearch}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="">All Statuses</option>
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            <select
              value={modalityFilter}
              onChange={(e) => setModalityFilter(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="">All Modalities</option>
              {MODALITIES.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
            <select
              value={priorityFilter}
              onChange={(e) => setPriorityFilter(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="">All Priorities</option>
              {PRIORITIES.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={() => {
                setModalError(null);
                setCreateOpen(true);
              }}
              className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-medicore-700"
            >
              <Plus className="h-4 w-4" /> Create Radiology Order
            </button>
          </div>
        }
        columns={[
          { key: "order_number", header: "Order #" },
          { key: "patient_name", header: "Patient" },
          { key: "modality", header: "Modality" },
          { key: "body_part", header: "Body Part" },
          {
            key: "scheduled_at",
            header: "Scheduled",
            render: (r) => (r.scheduled_at ? new Date(r.scheduled_at).toLocaleString() : "—"),
          },
          { key: "priority", header: "Priority", render: (r) => <StatusBadge status={String(r.priority)} /> },
          { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
          {
            key: "actions",
            header: "Actions",
            render: (r) => (
              <div className="flex flex-wrap gap-1.5">
                {r.status === "ORDERED" && (
                  <button
                    type="button"
                    onClick={() => {
                      setModalError(null);
                      setScheduledAtLocal(defaultLocalDateTime());
                      setScheduleOrder(r);
                    }}
                    className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white"
                  >
                    Schedule
                  </button>
                )}
                {r.status === "SCHEDULED" && (
                  <button
                    type="button"
                    onClick={() => {
                      setModalError(null);
                      setCompleteForm({ study_uid: "", findings: "" });
                      setCompleteOrder(r);
                    }}
                    className="rounded bg-indigo-600 px-2.5 py-1 text-xs font-semibold text-white"
                  >
                    Complete Scan
                  </button>
                )}
                {r.status === "COMPLETED" && (
                  <button
                    type="button"
                    onClick={() => {
                      setModalError(null);
                      setReportForm({ findings: "", impression: "", is_critical: false });
                      setFinalizeOrder(r);
                    }}
                    className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white"
                  >
                    Finalize Report
                  </button>
                )}
              </div>
            ),
          },
        ]}
      />

      <DataTable
        title="Imaging Study Records"
        loading={loading}
        data={records}
        search={recordSearch}
        onSearchChange={setRecordSearch}
        actions={
          <label className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={criticalOnly}
              onChange={(e) => setCriticalOnly(e.target.checked)}
            />
            Critical Findings Only
          </label>
        }
        columns={[
          { key: "order_number", header: "Order #" },
          { key: "modality", header: "Modality" },
          { key: "body_part", header: "Body Part" },
          { key: "study_uid", header: "Study UID" },
          { key: "impression", header: "Impression" },
          { key: "radiologist_name", header: "Radiologist" },
          {
            key: "is_critical",
            header: "Alert",
            render: (r) => <StatusBadge status={r.is_critical ? "CRITICAL" : "ACTIVE"} />,
          },
        ]}
      />

      {/* Create Radiology Order Modal */}
      <Modal open={createOpen} title="Create Radiology Order" onClose={() => setCreateOpen(false)}>
        <form onSubmit={handleCreateOrder} className="space-y-4">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {modalError}
            </div>
          )}
          <select
            required
            value={createForm.patient}
            onChange={(e) => setCreateForm({ ...createForm, patient: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Patient...</option>
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.mrn} — {p.first_name} {p.last_name}
              </option>
            ))}
          </select>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <select
              value={createForm.modality}
              onChange={(e) => setCreateForm({ ...createForm, modality: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {MODALITIES.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
            <select
              value={createForm.priority}
              onChange={(e) => setCreateForm({ ...createForm, priority: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {PRIORITIES.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </select>
          </div>
          <input
            required
            placeholder="Body Part / Region (e.g. Chest PA, Brain)"
            value={createForm.body_part}
            onChange={(e) => setCreateForm({ ...createForm, body_part: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <textarea
            placeholder="Clinical Indication"
            value={createForm.clinical_indication}
            onChange={(e) => setCreateForm({ ...createForm, clinical_indication: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setCreateOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Submit Order
            </button>
          </div>
        </form>
      </Modal>

      {/* Schedule Scan Modal */}
      <Modal
        open={Boolean(scheduleOrder)}
        title={`Schedule Imaging${scheduleOrder ? ` — ${scheduleOrder.order_number}` : ""}`}
        onClose={() => setScheduleOrder(null)}
      >
        <form onSubmit={handleSchedule} className="space-y-4">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {modalError}
            </div>
          )}
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Scheduled Date & Time</label>
            <input
              type="datetime-local"
              required
              value={scheduledAtLocal}
              onChange={(e) => setScheduledAtLocal(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setScheduleOrder(null)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white">
              Confirm Schedule
            </button>
          </div>
        </form>
      </Modal>

      {/* Complete Scan Modal */}
      <Modal
        open={Boolean(completeOrder)}
        title={`Complete Imaging Scan${completeOrder ? ` — ${completeOrder.order_number}` : ""}`}
        onClose={() => setCompleteOrder(null)}
      >
        <form onSubmit={handleCompleteScan} className="space-y-4">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {modalError}
            </div>
          )}
          <input
            placeholder="DICOM Study UID (optional — auto-generated if blank)"
            value={completeForm.study_uid}
            onChange={(e) => setCompleteForm({ ...completeForm, study_uid: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <textarea
            placeholder="Technician Acquisition Notes / Initial Findings (optional)"
            value={completeForm.findings}
            onChange={(e) => setCompleteForm({ ...completeForm, findings: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setCompleteOrder(null)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white">
              Mark Scan Completed
            </button>
          </div>
        </form>
      </Modal>

      {/* Finalize Report Modal */}
      <Modal
        open={Boolean(finalizeOrder)}
        title={`Finalize Radiology Report${finalizeOrder ? ` — ${finalizeOrder.order_number}` : ""}`}
        onClose={() => setFinalizeOrder(null)}
      >
        <form onSubmit={handleFinalizeReport} className="space-y-4">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {modalError}
            </div>
          )}
          <textarea
            rows={3}
            placeholder="Detailed Findings"
            value={reportForm.findings}
            onChange={(e) => setReportForm({ ...reportForm, findings: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <textarea
            rows={2}
            required
            placeholder="Radiologist Impression (required)"
            value={reportForm.impression}
            onChange={(e) => setReportForm({ ...reportForm, impression: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <label className="flex items-center gap-2 text-sm font-medium text-rose-700">
            <input
              type="checkbox"
              checked={reportForm.is_critical}
              onChange={(e) => setReportForm({ ...reportForm, is_critical: e.target.checked })}
            />
            Critical Finding Alert (requires immediate clinical escalation)
          </label>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setFinalizeOrder(null)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white">
              Finalize & Sign Report
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

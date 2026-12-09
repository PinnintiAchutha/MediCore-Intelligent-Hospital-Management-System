import React, { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Calendar,
  FileText,
  FolderUp,
  HeartPulse,
  Pill,
  Plus,
  ShieldCheck,
  TestTube2,
  UserCheck,
  X,
} from "lucide-react";
import { api } from "../../api/client";
import { DataTable, type Column } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { StatusBadge } from "../../components/StatusBadge";

interface Patient {
  id: string;
  mrn: string;
  first_name: string;
  last_name: string;
  full_name?: string;
  date_of_birth: string | null;
  age?: number | null;
  gender: string;
  blood_group: string;
  phone: string;
  email: string;
  address?: string;
  city: string;
  emergency_contact_name?: string;
  emergency_contact_phone?: string;
  masked_national_id?: string;
  insurance_member_id?: string;
  marital_status?: string;
  occupation?: string;
}

interface PatientDocument {
  id: string;
  document_type: string;
  title: string;
  file?: string;
  ai_classified_category?: string;
  uploaded_by_name?: string;
  created_at: string;
}

interface PortalSummary {
  patient: Patient;
  upcoming_appointments: Array<{
    id: string;
    appointment_number: string;
    status: string;
    date: string | null;
    start_time?: string | null;
    doctor_name: string;
    department_name: string;
    reason: string;
  }>;
  recent_vitals: Array<{
    id: string;
    temperature_c?: string | number | null;
    heart_rate_bpm?: number | null;
    systolic_bp?: number | null;
    diastolic_bp?: number | null;
    spo2_pct?: string | number | null;
    bmi?: string | number | null;
    is_abnormal?: boolean;
    recorded_at?: string;
  }>;
  active_prescriptions: Array<{
    id: string;
    prescription_number: string;
    status: string;
    prescribed_at?: string | null;
    doctor_name: string;
    notes?: string;
  }>;
  lab_orders: Array<{
    id: string;
    order_number: string;
    status: string;
    priority?: string;
    test_name?: string;
    ordered_at?: string;
  }>;
  unpaid_invoices_count: number;
}

interface PatientTimeline {
  vitals?: PortalSummary["recent_vitals"];
  allergies?: Array<{
    id: string;
    allergen: string;
    allergy_type: string;
    reaction: string;
    severity: string;
    status: string;
  }>;
  diagnoses?: Array<{
    id: string;
    icd10_code: string;
    description: string;
    diagnosis_type: string;
    status: string;
    diagnosed_at?: string;
  }>;
  clinical_notes?: Array<{
    id: string;
    note_type: string;
    assessment: string;
    plan: string;
    is_signed: boolean;
    author_name?: string;
    created_at?: string;
  }>;
  events?: Array<{
    type: string;
    id: string;
    timestamp: string;
    title: string;
    details?: Record<string, unknown>;
  }>;
}

function extractApiError(err: unknown, fallback: string): string {
  const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map(String).join(" ");
  if (detail && typeof detail === "object") {
    return Object.entries(detail as Record<string, unknown>)
      .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(", ") : String(v)}`)
      .join(" | ");
  }
  return fallback;
}

const INITIAL_PATIENT_FORM = {
  first_name: "",
  last_name: "",
  date_of_birth: "1990-01-01",
  gender: "MALE",
  blood_group: "O+",
  phone: "",
  email: "",
  address: "",
  city: "",
  emergency_contact_name: "",
  emergency_contact_phone: "",
  insurance_member_id: "",
  marital_status: "",
  occupation: "",
  national_id: "",
};

export const PatientsPage: React.FC = () => {
  const [items, setItems] = useState<Patient[]>([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [savingPatient, setSavingPatient] = useState(false);
  const [form, setForm] = useState(INITIAL_PATIENT_FORM);

  // Patient 360 Chart Drawer state
  const [chartOpen, setChartOpen] = useState(false);
  const [chartTab, setChartTab] = useState<"overview" | "clinical" | "documents" | "timeline">("overview");
  const [chartLoading, setChartLoading] = useState(false);
  const [chartError, setChartError] = useState<string | null>(null);
  const [selectedPatient, setSelectedPatient] = useState<Patient | null>(null);
  const [portalSummary, setPortalSummary] = useState<PortalSummary | null>(null);
  const [timeline, setTimeline] = useState<PatientTimeline | null>(null);
  const [documents, setDocuments] = useState<PatientDocument[]>([]);

  // Document upload form state
  const [docTitle, setDocTitle] = useState("");
  const [docType, setDocType] = useState("LAB_REPORT");
  const [docFile, setDocFile] = useState<File | null>(null);
  const [uploadingDoc, setUploadingDoc] = useState(false);
  const [docMessage, setDocMessage] = useState<string | null>(null);

  const loadPatients = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get("/patients/patients/", { params: { page, search } });
      setItems(res.data.results ?? []);
      setCount(res.data.count ?? 0);
    } catch {
      setError("Failed to load patients.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPatients();
  }, [page, search]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingPatient(true);
    setError(null);
    try {
      const payload = {
        ...form,
        date_of_birth: form.date_of_birth || null,
      };
      await api.post("/patients/patients/", payload);
      setModalOpen(false);
      setForm(INITIAL_PATIENT_FORM);
      loadPatients();
    } catch (err) {
      setError(extractApiError(err, "Could not register patient. Check fields."));
    } finally {
      setSavingPatient(false);
    }
  };

  const loadPatient360 = async (patient: Patient) => {
    setSelectedPatient(patient);
    setChartOpen(true);
    setChartTab("overview");
    setChartLoading(true);
    setChartError(null);
    setDocMessage(null);
    setPortalSummary(null);
    setTimeline(null);
    setDocuments([]);

    const [portalRes, timelineRes, docsRes] = await Promise.allSettled([
      api.get("/patients/patients/portal_summary/", { params: { patient_id: patient.id } }),
      api.get("/emr/medical-records/patient_timeline/", { params: { patient_id: patient.id } }),
      api.get("/patients/documents/", { params: { patient: patient.id, page_size: 25 } }),
    ]);

    if (portalRes.status === "fulfilled") {
      setPortalSummary(portalRes.value.data);
      if (portalRes.value.data?.patient) {
        setSelectedPatient(portalRes.value.data.patient);
      }
    }
    if (timelineRes.status === "fulfilled") {
      setTimeline(timelineRes.value.data);
    }
    if (docsRes.status === "fulfilled") {
      setDocuments(docsRes.value.data.results ?? []);
    }
    if (
      portalRes.status === "rejected" &&
      timelineRes.status === "rejected" &&
      docsRes.status === "rejected"
    ) {
      setChartError("Unable to load Patient 360 chart details.");
    }
    setChartLoading(false);
  };

  const handleUploadDocument = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPatient || !docFile) return;
    setUploadingDoc(true);
    setChartError(null);
    setDocMessage(null);

    const formData = new FormData();
    formData.append("patient", selectedPatient.id);
    formData.append("document_type", docType);
    formData.append("title", docTitle.trim());
    formData.append("file", docFile);

    try {
      await api.post("/patients/documents/", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setDocTitle("");
      setDocFile(null);
      setDocMessage("Document uploaded and attached to patient chart.");
      const docsRes = await api.get("/patients/documents/", {
        params: { patient: selectedPatient.id, page_size: 25 },
      });
      setDocuments(docsRes.data.results ?? []);
    } catch (err) {
      setChartError(extractApiError(err, "Document upload failed. Allowed: PDF, PNG, JPG, TXT, CSV, JSON (max 10 MB)."));
    } finally {
      setUploadingDoc(false);
    }
  };

  const columns: Column<Patient>[] = [
    { key: "mrn", header: "MRN" },
    {
      key: "name",
      header: "Patient Name",
      render: (r) => (
        <div>
          <div className="font-semibold text-slate-900">
            {r.first_name} {r.last_name}
          </div>
          <div className="text-xs text-slate-500">{r.email || r.phone || "No contact info"}</div>
        </div>
      ),
    },
    { key: "gender", header: "Gender", render: (r) => <StatusBadge status={r.gender} /> },
    { key: "blood_group", header: "Blood" },
    {
      key: "age",
      header: "Age / DOB",
      render: (r) => (
        <span className="text-xs text-slate-700">
          {r.age != null ? `${r.age} yrs` : "-"} {r.date_of_birth ? `(${r.date_of_birth})` : ""}
        </span>
      ),
    },
    { key: "phone", header: "Phone" },
    {
      key: "masked_national_id",
      header: "National ID (Masked)",
      render: (r) => <span className="font-mono text-xs text-slate-600">{r.masked_national_id || "—"}</span>,
    },
    {
      key: "actions",
      header: "Actions",
      render: (r) => (
        <button
          type="button"
          onClick={() => loadPatient360(r)}
          className="inline-flex items-center gap-1.5 rounded-lg border border-medicore-200 bg-medicore-50 px-2.5 py-1 text-xs font-semibold text-medicore-700 hover:bg-medicore-100"
        >
          <UserCheck className="h-3.5 w-3.5" /> Patient 360
        </button>
      ),
    },
  ];

  const recentVitals = timeline?.vitals ?? portalSummary?.recent_vitals ?? [];
  const allergies = timeline?.allergies ?? [];
  const diagnoses = timeline?.diagnoses ?? [];
  const clinicalNotes = timeline?.clinical_notes ?? [];

  return (
    <div className="space-y-6">
      <DataTable
        title="Patient Registry & Portal Directory"
        columns={columns}
        data={items}
        loading={loading}
        error={error}
        search={search}
        onSearchChange={(v) => {
          setPage(1);
          setSearch(v);
        }}
        page={page}
        totalCount={count}
        onPageChange={setPage}
        actions={
          <button
            type="button"
            onClick={() => setModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-medicore-700"
          >
            <Plus className="h-4 w-4" /> Register Patient
          </button>
        }
      />

      {/* Register New Patient Modal */}
      <Modal open={modalOpen} title="Register New Patient" onClose={() => setModalOpen(false)}>
        <form onSubmit={handleCreate} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <label className="text-xs font-medium text-slate-700">
            First Name *
            <input
              required
              placeholder="First Name"
              value={form.first_name}
              onChange={(e) => setForm({ ...form, first_name: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Last Name *
            <input
              required
              placeholder="Last Name"
              value={form.last_name}
              onChange={(e) => setForm({ ...form, last_name: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Date of Birth *
            <input
              type="date"
              required
              value={form.date_of_birth}
              onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Gender
            <select
              value={form.gender}
              onChange={(e) => setForm({ ...form, gender: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="MALE">Male</option>
              <option value="FEMALE">Female</option>
              <option value="OTHER">Other</option>
              <option value="UNKNOWN">Unknown</option>
            </select>
          </label>
          <label className="text-xs font-medium text-slate-700">
            Blood Group
            <select
              value={form.blood_group}
              onChange={(e) => setForm({ ...form, blood_group: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-", "UNKNOWN"].map((bg) => (
                <option key={bg} value={bg}>
                  {bg}
                </option>
              ))}
            </select>
          </label>
          <label className="text-xs font-medium text-slate-700">
            Phone *
            <input
              required
              placeholder="+1-555-0100"
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Email
            <input
              type="email"
              placeholder="patient@example.com"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700">
            City
            <input
              placeholder="City"
              value={form.city}
              onChange={(e) => setForm({ ...form, city: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700 sm:col-span-2">
            Address
            <input
              placeholder="Street address"
              value={form.address}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Emergency Contact Name
            <input
              placeholder="Full name"
              value={form.emergency_contact_name}
              onChange={(e) => setForm({ ...form, emergency_contact_name: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Emergency Contact Phone
            <input
              placeholder="Phone number"
              value={form.emergency_contact_phone}
              onChange={(e) => setForm({ ...form, emergency_contact_phone: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Insurance Member ID
            <input
              placeholder="INS-..."
              value={form.insurance_member_id}
              onChange={(e) => setForm({ ...form, insurance_member_id: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700">
            Marital Status
            <select
              value={form.marital_status}
              onChange={(e) => setForm({ ...form, marital_status: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">Unspecified</option>
              <option value="SINGLE">Single</option>
              <option value="MARRIED">Married</option>
              <option value="DIVORCED">Divorced</option>
              <option value="WIDOWED">Widowed</option>
              <option value="OTHER">Other</option>
            </select>
          </label>
          <label className="text-xs font-medium text-slate-700">
            Occupation
            <input
              placeholder="Occupation"
              value={form.occupation}
              onChange={(e) => setForm({ ...form, occupation: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-700">
            National ID (Encrypted at rest)
            <input
              placeholder="SSN / National ID"
              value={form.national_id}
              onChange={(e) => setForm({ ...form, national_id: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <div className="mt-2 flex justify-end gap-2 sm:col-span-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={savingPatient}
              className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white hover:bg-medicore-700 disabled:opacity-50"
            >
              {savingPatient ? "Saving..." : "Save Patient"}
            </button>
          </div>
        </form>
      </Modal>

      {/* Patient 360 Chart Drawer */}
      {chartOpen && selectedPatient && (
        <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/50 backdrop-blur-sm">
          <div className="flex h-full w-full max-w-4xl flex-col bg-white shadow-2xl">
            {/* Drawer Header */}
            <div className="flex items-start justify-between border-b border-slate-200 bg-slate-50 px-6 py-4">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-lg font-bold text-slate-900">
                    {selectedPatient.first_name} {selectedPatient.last_name}
                  </h2>
                  <span className="rounded bg-medicore-100 px-2 py-0.5 font-mono text-xs font-semibold text-medicore-800">
                    {selectedPatient.mrn}
                  </span>
                  <StatusBadge status={selectedPatient.gender} />
                  <span className="rounded-full border border-rose-200 bg-rose-50 px-2 py-0.5 text-xs font-semibold text-rose-700">
                    {selectedPatient.blood_group || "Unknown"}
                  </span>
                </div>
                <div className="mt-1 flex flex-wrap gap-4 text-xs text-slate-600">
                  <span>DOB: {selectedPatient.date_of_birth || "—"} ({selectedPatient.age ?? "—"} yrs)</span>
                  <span>Phone: {selectedPatient.phone || "—"}</span>
                  <span className="inline-flex items-center gap-1">
                    <ShieldCheck className="h-3.5 w-3.5 text-teal-600" />
                    National ID: <strong className="font-mono">{selectedPatient.masked_national_id || "Not provided"}</strong>
                  </span>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setChartOpen(false)}
                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-200 hover:text-slate-800"
                aria-label="Close Patient 360 Chart"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {/* Drawer Sub-tabs */}
            <div className="flex gap-2 border-b border-slate-200 px-6 py-2.5">
              {(
                [
                  ["overview", "Overview & Portal"],
                  ["clinical", `Vitals, Allergies & Diagnoses`],
                  ["documents", `Documents (${documents.length})`],
                  ["timeline", "Clinical Timeline"],
                ] as const
              ).map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => setChartTab(key)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                    chartTab === key
                      ? "bg-medicore-600 text-white"
                      : "text-slate-600 hover:bg-slate-100"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            {/* Drawer Content */}
            <div className="flex-1 overflow-y-auto p-6 space-y-5">
              {chartError && (
                <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
                  {chartError}
                </div>
              )}

              {chartLoading ? (
                <div className="space-y-3">
                  {[1, 2, 3].map((n) => (
                    <div key={n} className="h-20 animate-pulse rounded-xl bg-slate-100" />
                  ))}
                </div>
              ) : (
                <>
                  {chartTab === "overview" && (
                    <div className="space-y-5">
                      {/* Quick Portal KPIs */}
                      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                          <div className="flex items-center gap-1.5 text-xs text-slate-500">
                            <Calendar className="h-3.5 w-3.5 text-medicore-600" /> Upcoming Appts
                          </div>
                          <div className="mt-1 text-xl font-bold text-slate-900">
                            {portalSummary?.upcoming_appointments.length ?? 0}
                          </div>
                        </div>
                        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                          <div className="flex items-center gap-1.5 text-xs text-slate-500">
                            <Pill className="h-3.5 w-3.5 text-teal-600" /> Active Rx
                          </div>
                          <div className="mt-1 text-xl font-bold text-slate-900">
                            {portalSummary?.active_prescriptions.length ?? 0}
                          </div>
                        </div>
                        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                          <div className="flex items-center gap-1.5 text-xs text-slate-500">
                            <TestTube2 className="h-3.5 w-3.5 text-indigo-600" /> Lab Orders
                          </div>
                          <div className="mt-1 text-xl font-bold text-slate-900">
                            {portalSummary?.lab_orders.length ?? 0}
                          </div>
                        </div>
                        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                          <div className="flex items-center gap-1.5 text-xs text-slate-500">
                            <AlertTriangle className="h-3.5 w-3.5 text-amber-600" /> Unpaid Invoices
                          </div>
                          <div className="mt-1 text-xl font-bold text-slate-900">
                            {portalSummary?.unpaid_invoices_count ?? 0}
                          </div>
                        </div>
                      </div>

                      {/* Demographics Card */}
                      <div className="rounded-xl border border-slate-200 p-4">
                        <h3 className="mb-3 text-sm font-semibold text-slate-900">
                          Demographics & Contact Profile
                        </h3>
                        <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-xs sm:grid-cols-3">
                          <div>
                            <dt className="text-slate-500">Email</dt>
                            <dd className="font-medium text-slate-900">{selectedPatient.email || "—"}</dd>
                          </div>
                          <div>
                            <dt className="text-slate-500">City</dt>
                            <dd className="font-medium text-slate-900">{selectedPatient.city || "—"}</dd>
                          </div>
                          <div>
                            <dt className="text-slate-500">Marital Status</dt>
                            <dd className="font-medium text-slate-900">{selectedPatient.marital_status || "—"}</dd>
                          </div>
                          <div>
                            <dt className="text-slate-500">Occupation</dt>
                            <dd className="font-medium text-slate-900">{selectedPatient.occupation || "—"}</dd>
                          </div>
                          <div>
                            <dt className="text-slate-500">Insurance ID</dt>
                            <dd className="font-medium text-slate-900">{selectedPatient.insurance_member_id || "—"}</dd>
                          </div>
                          <div>
                            <dt className="text-slate-500">Emergency Contact</dt>
                            <dd className="font-medium text-slate-900">
                              {selectedPatient.emergency_contact_name
                                ? `${selectedPatient.emergency_contact_name} (${selectedPatient.emergency_contact_phone || ""})`
                                : "—"}
                            </dd>
                          </div>
                          <div className="col-span-2 sm:col-span-3">
                            <dt className="text-slate-500">Address</dt>
                            <dd className="font-medium text-slate-900">{selectedPatient.address || "—"}</dd>
                          </div>
                        </dl>
                      </div>

                      {/* Portal Sections */}
                      <div className="grid gap-4 md:grid-cols-2">
                        <div className="rounded-xl border border-slate-200 p-4">
                          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-600">
                            Upcoming Appointments
                          </h4>
                          {portalSummary?.upcoming_appointments?.length ? (
                            <ul className="space-y-2 text-xs">
                              {portalSummary.upcoming_appointments.map((a) => (
                                <li key={a.id} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2">
                                  <div>
                                    <div className="font-semibold text-slate-900">{a.appointment_number}</div>
                                    <div className="text-slate-600">
                                      {a.date} • Dr. {a.doctor_name}
                                    </div>
                                  </div>
                                  <StatusBadge status={a.status} />
                                </li>
                              ))}
                            </ul>
                          ) : (
                            <p className="text-xs text-slate-500">No upcoming appointments.</p>
                          )}
                        </div>

                        <div className="rounded-xl border border-slate-200 p-4">
                          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-600">
                            Active Prescriptions & Lab Orders
                          </h4>
                          <div className="space-y-2 text-xs">
                            {portalSummary?.active_prescriptions?.map((rx) => (
                              <div key={rx.id} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2">
                                <div>
                                  <div className="font-semibold text-slate-900">Rx {rx.prescription_number}</div>
                                  <div className="text-slate-600">Dr. {rx.doctor_name}</div>
                                </div>
                                <StatusBadge status={rx.status} />
                              </div>
                            ))}
                            {portalSummary?.lab_orders?.map((lab) => (
                              <div key={lab.id} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2">
                                <div>
                                  <div className="font-semibold text-slate-900">
                                    Lab {lab.order_number} {lab.test_name ? `— ${lab.test_name}` : ""}
                                  </div>
                                  <div className="text-slate-600">Priority: {lab.priority || "ROUTINE"}</div>
                                </div>
                                <StatusBadge status={lab.status} />
                              </div>
                            ))}
                            {!portalSummary?.active_prescriptions?.length && !portalSummary?.lab_orders?.length && (
                              <p className="text-slate-500">No active prescriptions or lab orders.</p>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {chartTab === "clinical" && (
                    <div className="space-y-5">
                      {/* Allergies */}
                      <div className="rounded-xl border border-slate-200 p-4">
                        <h4 className="mb-2 flex items-center gap-1.5 text-sm font-semibold text-slate-900">
                          <AlertTriangle className="h-4 w-4 text-rose-600" /> Recorded Allergies ({allergies.length})
                        </h4>
                        {allergies.length ? (
                          <div className="grid gap-2 sm:grid-cols-2">
                            {allergies.map((a) => (
                              <div key={a.id} className="rounded-lg border border-rose-100 bg-rose-50/50 p-3 text-xs">
                                <div className="flex items-center justify-between">
                                  <span className="font-semibold text-slate-900">{a.allergen}</span>
                                  <StatusBadge status={a.severity} />
                                </div>
                                <div className="mt-1 text-slate-600">
                                  {a.allergy_type} • Reaction: {a.reaction || "Not specified"}
                                </div>
                              </div>
                            ))}
                          </div>
                        ) : (
                          <p className="text-xs text-slate-500">No known allergies recorded.</p>
                        )}
                      </div>

                      {/* Recent Vitals */}
                      <div className="rounded-xl border border-slate-200 p-4">
                        <h4 className="mb-2 flex items-center gap-1.5 text-sm font-semibold text-slate-900">
                          <HeartPulse className="h-4 w-4 text-medicore-600" /> Recent Vital Signs ({recentVitals.length})
                        </h4>
                        {recentVitals.length ? (
                          <div className="overflow-x-auto">
                            <table className="min-w-full divide-y divide-slate-200 text-xs">
                              <thead className="bg-slate-50">
                                <tr>
                                  <th className="px-3 py-2 text-left font-semibold text-slate-600">Recorded</th>
                                  <th className="px-3 py-2 text-left font-semibold text-slate-600">Temp</th>
                                  <th className="px-3 py-2 text-left font-semibold text-slate-600">HR</th>
                                  <th className="px-3 py-2 text-left font-semibold text-slate-600">BP</th>
                                  <th className="px-3 py-2 text-left font-semibold text-slate-600">SpO2</th>
                                  <th className="px-3 py-2 text-left font-semibold text-slate-600">BMI</th>
                                  <th className="px-3 py-2 text-left font-semibold text-slate-600">Status</th>
                                </tr>
                              </thead>
                              <tbody className="divide-y divide-slate-100">
                                {recentVitals.map((v) => (
                                  <tr key={v.id}>
                                    <td className="px-3 py-2 text-slate-600">
                                      {v.recorded_at ? new Date(v.recorded_at).toLocaleString() : "—"}
                                    </td>
                                    <td className="px-3 py-2">{v.temperature_c ?? "—"} °C</td>
                                    <td className="px-3 py-2">{v.heart_rate_bpm ?? "—"} bpm</td>
                                    <td className="px-3 py-2">
                                      {v.systolic_bp && v.diastolic_bp ? `${v.systolic_bp}/${v.diastolic_bp}` : "—"}
                                    </td>
                                    <td className="px-3 py-2">{v.spo2_pct ?? "—"}%</td>
                                    <td className="px-3 py-2">{v.bmi ?? "—"}</td>
                                    <td className="px-3 py-2">
                                      <StatusBadge status={v.is_abnormal ? "CRITICAL" : "ACTIVE"} />
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        ) : (
                          <p className="text-xs text-slate-500">No vital signs recorded.</p>
                        )}
                      </div>

                      {/* Diagnoses & Clinical Notes */}
                      <div className="grid gap-4 md:grid-cols-2">
                        <div className="rounded-xl border border-slate-200 p-4">
                          <h4 className="mb-2 flex items-center gap-1.5 text-sm font-semibold text-slate-900">
                            <Activity className="h-4 w-4 text-teal-600" /> ICD-10 Diagnoses ({diagnoses.length})
                          </h4>
                          {diagnoses.length ? (
                            <ul className="space-y-2 text-xs">
                              {diagnoses.map((d) => (
                                <li key={d.id} className="rounded-lg bg-slate-50 p-2.5">
                                  <div className="flex items-center justify-between">
                                    <span className="font-semibold text-slate-900">
                                      {d.icd10_code ? `[${d.icd10_code}] ` : ""}
                                      {d.description}
                                    </span>
                                    <StatusBadge status={d.status} />
                                  </div>
                                  <div className="mt-0.5 text-slate-500">{d.diagnosis_type}</div>
                                </li>
                              ))}
                            </ul>
                          ) : (
                            <p className="text-xs text-slate-500">No diagnoses recorded.</p>
                          )}
                        </div>

                        <div className="rounded-xl border border-slate-200 p-4">
                          <h4 className="mb-2 flex items-center gap-1.5 text-sm font-semibold text-slate-900">
                            <FileText className="h-4 w-4 text-indigo-600" /> Clinical Notes ({clinicalNotes.length})
                          </h4>
                          {clinicalNotes.length ? (
                            <ul className="space-y-2 text-xs">
                              {clinicalNotes.map((n) => (
                                <li key={n.id} className="rounded-lg bg-slate-50 p-2.5">
                                  <div className="flex items-center justify-between">
                                    <span className="font-semibold text-slate-900">{n.note_type}</span>
                                    <StatusBadge status={n.is_signed ? "VERIFIED" : "PENDING"} />
                                  </div>
                                  <p className="mt-1 text-slate-700">{n.assessment || "No assessment text"}</p>
                                  {n.plan && <p className="mt-0.5 text-slate-500">Plan: {n.plan}</p>}
                                </li>
                              ))}
                            </ul>
                          ) : (
                            <p className="text-xs text-slate-500">No clinical notes recorded.</p>
                          )}
                        </div>
                      </div>
                    </div>
                  )}

                  {chartTab === "documents" && (
                    <div className="space-y-5">
                      <form onSubmit={handleUploadDocument} className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                        <h4 className="mb-3 flex items-center gap-1.5 text-sm font-semibold text-slate-900">
                          <FolderUp className="h-4 w-4 text-medicore-600" /> Upload Patient Document
                        </h4>
                        {docMessage && (
                          <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-700">
                            {docMessage}
                          </div>
                        )}
                        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                          <input
                            required
                            placeholder="Document Title (e.g. CBC Lab Report)"
                            value={docTitle}
                            onChange={(e) => setDocTitle(e.target.value)}
                            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
                          />
                          <select
                            value={docType}
                            onChange={(e) => setDocType(e.target.value)}
                            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
                          >
                            <option value="LAB_REPORT">Lab Report</option>
                            <option value="PRESCRIPTION">Prescription</option>
                            <option value="DISCHARGE_SUMMARY">Discharge Summary</option>
                            <option value="ID_PROOF">ID Proof</option>
                            <option value="IMAGING">Imaging</option>
                            <option value="OTHER">Other</option>
                          </select>
                          <input
                            required
                            type="file"
                            accept=".pdf,.png,.jpg,.jpeg,.txt,.csv,.json"
                            onChange={(e) => setDocFile(e.target.files?.[0] || null)}
                            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                          />
                        </div>
                        <div className="mt-3 flex items-center justify-between">
                          <span className="text-[11px] text-slate-500">
                            Allowed: PDF, PNG, JPG, TXT, CSV, JSON (max 10 MB)
                          </span>
                          <button
                            type="submit"
                            disabled={uploadingDoc || !docFile}
                            className="rounded-lg bg-medicore-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-medicore-700 disabled:opacity-50"
                          >
                            {uploadingDoc ? "Uploading..." : "Upload Document"}
                          </button>
                        </div>
                      </form>

                      <div className="rounded-xl border border-slate-200 p-4">
                        <h4 className="mb-3 text-sm font-semibold text-slate-900">
                          Attached Documents ({documents.length})
                        </h4>
                        {documents.length ? (
                          <ul className="divide-y divide-slate-100 text-xs">
                            {documents.map((doc) => (
                              <li key={doc.id} className="flex items-center justify-between py-2.5">
                                <div>
                                  <div className="font-semibold text-slate-900">{doc.title}</div>
                                  <div className="text-slate-500">
                                    {doc.document_type} • Uploaded{" "}
                                    {new Date(doc.created_at).toLocaleDateString()}
                                    {doc.uploaded_by_name ? ` by ${doc.uploaded_by_name}` : ""}
                                  </div>
                                </div>
                                <div className="flex items-center gap-2">
                                  {doc.ai_classified_category && (
                                    <StatusBadge status={doc.ai_classified_category} />
                                  )}
                                  {doc.file && (
                                    <a
                                      href={doc.file}
                                      target="_blank"
                                      rel="noreferrer"
                                      className="rounded border border-slate-300 px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-50"
                                    >
                                      Open
                                    </a>
                                  )}
                                </div>
                              </li>
                            ))}
                          </ul>
                        ) : (
                          <p className="text-xs text-slate-500">No documents attached to this patient yet.</p>
                        )}
                      </div>
                    </div>
                  )}

                  {chartTab === "timeline" && (
                    <div className="rounded-xl border border-slate-200 p-4">
                      <h4 className="mb-3 text-sm font-semibold text-slate-900">
                        Longitudinal Clinical Timeline
                      </h4>
                      {timeline?.events?.length ? (
                        <ol className="space-y-3 border-l-2 border-slate-200 pl-4 text-xs">
                          {timeline.events.map((ev) => (
                            <li key={`${ev.type}-${ev.id}`} className="relative">
                              <span className="absolute -left-[21px] top-1 h-2.5 w-2.5 rounded-full bg-medicore-600" />
                              <div className="flex items-center justify-between">
                                <span className="font-semibold text-slate-900">{ev.title}</span>
                                <span className="text-[11px] text-slate-500">
                                  {new Date(ev.timestamp).toLocaleString()}
                                </span>
                              </div>
                              <div className="mt-0.5 text-[11px] uppercase tracking-wide text-medicore-700">
                                {ev.type.replace(/_/g, " ")}
                              </div>
                            </li>
                          ))}
                        </ol>
                      ) : (
                        <p className="text-xs text-slate-500">No clinical timeline events found.</p>
                      )}
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

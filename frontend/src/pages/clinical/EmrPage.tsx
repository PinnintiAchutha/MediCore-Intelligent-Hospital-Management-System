import React, { useEffect, useState } from "react";
import { CheckCircle2, Eye, Plus } from "lucide-react";
import { api } from "../../api/client";
import { DataTable, type Column } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { StatusBadge } from "../../components/StatusBadge";

interface Vital {
  id: string;
  patient_name?: string;
  patient_mrn?: string;
  patient: string;
  temperature_c: number;
  heart_rate_bpm: number;
  systolic_bp: number;
  diastolic_bp: number;
  respiratory_rate?: number;
  spo2_pct: number;
  bmi: number;
  is_abnormal: boolean;
  recorded_at: string;
}

interface ClinicalNote {
  id: string;
  patient: string;
  patient_name?: string;
  patient_mrn?: string;
  author_name?: string;
  note_type: string;
  subjective?: string;
  objective?: string;
  assessment: string;
  plan: string;
  encounter_ref?: string;
  is_signed: boolean;
  signed_at?: string | null;
  created_at?: string;
}

interface DiagnosisItem {
  id: string;
  patient: string;
  patient_name?: string;
  doctor_name?: string;
  icd10_code: string;
  description: string;
  diagnosis_type: string;
  status: string;
  notes?: string;
  diagnosed_at?: string;
}

interface AllergyItem {
  id: string;
  patient: string;
  patient_name?: string;
  allergen: string;
  allergy_type: string;
  reaction: string;
  severity: string;
  status: string;
  onset_date?: string | null;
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

export const EmrPage: React.FC = () => {
  const [tab, setTab] = useState<"vitals" | "notes" | "diagnoses" | "allergies">("vitals");
  const [patientFilter, setPatientFilter] = useState("");
  const [vitals, setVitals] = useState<Vital[]>([]);
  const [notes, setNotes] = useState<ClinicalNote[]>([]);
  const [diagnoses, setDiagnoses] = useState<DiagnosisItem[]>([]);
  const [allergies, setAllergies] = useState<AllergyItem[]>([]);
  const [patients, setPatients] = useState<
    Array<{ id: string; first_name: string; last_name: string; mrn: string }>
  >([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Modals
  const [vitalModalOpen, setVitalModalOpen] = useState(false);
  const [noteModalOpen, setNoteModalOpen] = useState(false);
  const [diagnosisModalOpen, setDiagnosisModalOpen] = useState(false);
  const [allergyModalOpen, setAllergyModalOpen] = useState(false);
  const [viewNote, setViewNote] = useState<ClinicalNote | null>(null);

  const [vitalForm, setVitalForm] = useState({
    patient: "",
    temperature_c: 36.8,
    heart_rate_bpm: 76,
    systolic_bp: 120,
    diastolic_bp: 80,
    respiratory_rate: 16,
    spo2_pct: 98,
    weight_kg: 70,
    height_cm: 172,
    pain_score: 0,
  });

  const [noteForm, setNoteForm] = useState({
    patient: "",
    note_type: "SOAP",
    encounter_ref: "",
    subjective: "",
    objective: "",
    assessment: "",
    plan: "",
  });

  const [diagnosisForm, setDiagnosisForm] = useState({
    patient: "",
    icd10_code: "",
    description: "",
    diagnosis_type: "PRIMARY",
    status: "ACTIVE",
    notes: "",
  });

  const [allergyForm, setAllergyForm] = useState({
    patient: "",
    allergen: "",
    allergy_type: "DRUG",
    severity: "MODERATE",
    status: "ACTIVE",
    onset_date: "",
    reaction: "",
  });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    const params = patientFilter ? { patient: patientFilter } : {};
    try {
      const [v, n, d, a, p] = await Promise.all([
        api.get("/emr/vitals/", { params }),
        api.get("/emr/clinical-notes/", { params }),
        api.get("/emr/diagnoses/", { params }),
        api.get("/emr/allergies/", { params }),
        api.get("/patients/patients/?page_size=100"),
      ]);
      setVitals(v.data.results ?? []);
      setNotes(n.data.results ?? []);
      setDiagnoses(d.data.results ?? []);
      setAllergies(a.data.results ?? []);
      setPatients(p.data.results ?? []);
    } catch {
      setError("Failed to load EMR records.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [patientFilter]);

  const recordVitals = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.post("/emr/vitals/", vitalForm);
      setVitalModalOpen(false);
      loadData();
    } catch (err) {
      setError(extractApiError(err, "Failed to save vital signs."));
    }
  };

  const createNote = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.post("/emr/clinical-notes/", noteForm);
      setNoteModalOpen(false);
      setNoteForm({
        patient: patientFilter || "",
        note_type: "SOAP",
        encounter_ref: "",
        subjective: "",
        objective: "",
        assessment: "",
        plan: "",
      });
      setTab("notes");
      loadData();
    } catch (err) {
      setError(extractApiError(err, "Failed to create SOAP clinical note."));
    }
  };

  const createDiagnosis = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.post("/emr/diagnoses/", diagnosisForm);
      setDiagnosisModalOpen(false);
      setDiagnosisForm({
        patient: patientFilter || "",
        icd10_code: "",
        description: "",
        diagnosis_type: "PRIMARY",
        status: "ACTIVE",
        notes: "",
      });
      setTab("diagnoses");
      loadData();
    } catch (err) {
      setError(extractApiError(err, "Failed to record ICD-10 diagnosis."));
    }
  };

  const createAllergy = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.post("/emr/allergies/", {
        ...allergyForm,
        onset_date: allergyForm.onset_date || null,
      });
      setAllergyModalOpen(false);
      setAllergyForm({
        patient: patientFilter || "",
        allergen: "",
        allergy_type: "DRUG",
        severity: "MODERATE",
        status: "ACTIVE",
        onset_date: "",
        reaction: "",
      });
      setTab("allergies");
      loadData();
    } catch (err) {
      setError(extractApiError(err, "Failed to record allergy."));
    }
  };

  const signNote = async (id: string) => {
    setError(null);
    try {
      await api.post(`/emr/clinical-notes/${id}/sign/`);
      loadData();
    } catch (err) {
      setError(extractApiError(err, "Unable to sign clinical note."));
    }
  };

  const openModalWithFilter = (setter: React.Dispatch<React.SetStateAction<boolean>>) => {
    if (patientFilter) {
      setVitalForm((f) => ({ ...f, patient: f.patient || patientFilter }));
      setNoteForm((f) => ({ ...f, patient: f.patient || patientFilter }));
      setDiagnosisForm((f) => ({ ...f, patient: f.patient || patientFilter }));
      setAllergyForm((f) => ({ ...f, patient: f.patient || patientFilter }));
    }
    setter(true);
  };

  const vitalCols: Column<Vital>[] = [
    { key: "patient_name", header: "Patient", render: (r) => r.patient_name || r.patient },
    { key: "temperature_c", header: "Temp (°C)" },
    { key: "heart_rate_bpm", header: "HR (bpm)" },
    { key: "bp", header: "BP", render: (r) => `${r.systolic_bp}/${r.diastolic_bp}` },
    { key: "spo2_pct", header: "SpO2 (%)" },
    { key: "bmi", header: "BMI" },
    {
      key: "is_abnormal",
      header: "Status",
      render: (r) => <StatusBadge status={r.is_abnormal ? "CRITICAL" : "ACTIVE"} />,
    },
  ];

  const noteCols: Column<ClinicalNote>[] = [
    { key: "patient_name", header: "Patient", render: (r) => r.patient_name || r.patient },
    { key: "note_type", header: "Type" },
    {
      key: "assessment",
      header: "Assessment",
      render: (r) => <span className="line-clamp-2 max-w-xs whitespace-normal">{r.assessment || "-"}</span>,
    },
    {
      key: "plan",
      header: "Plan",
      render: (r) => <span className="line-clamp-2 max-w-xs whitespace-normal">{r.plan || "-"}</span>,
    },
    { key: "author_name", header: "Author" },
    {
      key: "is_signed",
      header: "Signature",
      render: (r) => (
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => setViewNote(r)}
            className="inline-flex items-center gap-1 rounded border border-slate-300 px-2 py-1 text-xs text-slate-700 hover:bg-slate-50"
          >
            <Eye className="h-3.5 w-3.5" /> View
          </button>
          {r.is_signed ? (
            <StatusBadge status="VERIFIED" />
          ) : (
            <button
              type="button"
              onClick={() => signNote(r.id)}
              className="inline-flex items-center gap-1 rounded bg-medicore-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-medicore-700"
            >
              <CheckCircle2 className="h-3.5 w-3.5" /> Sign Note
            </button>
          )}
        </div>
      ),
    },
  ];

  const diagnosisCols: Column<DiagnosisItem>[] = [
    { key: "patient_name", header: "Patient", render: (r) => r.patient_name || r.patient },
    { key: "icd10_code", header: "ICD-10" },
    { key: "description", header: "Description" },
    { key: "diagnosis_type", header: "Type" },
    { key: "doctor_name", header: "Diagnosed By" },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
  ];

  const allergyCols: Column<AllergyItem>[] = [
    { key: "patient_name", header: "Patient", render: (r) => r.patient_name || r.patient },
    { key: "allergen", header: "Allergen" },
    { key: "allergy_type", header: "Type" },
    { key: "reaction", header: "Reaction" },
    { key: "severity", header: "Severity", render: (r) => <StatusBadge status={String(r.severity)} /> },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {(["vitals", "notes", "diagnoses", "allergies"] as const).map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => setTab(t)}
              className={`rounded-lg px-4 py-2 text-xs font-semibold uppercase ${
                tab === t ? "bg-medicore-600 text-white" : "border border-slate-200 bg-white text-slate-700"
              }`}
            >
              {t}
            </button>
          ))}
          <select
            aria-label="Filter by patient"
            value={patientFilter}
            onChange={(e) => setPatientFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-700"
          >
            <option value="">All Patients</option>
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.mrn} — {p.first_name} {p.last_name}
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => openModalWithFilter(setVitalModalOpen)}
            className="inline-flex items-center gap-1 rounded-lg bg-medicore-600 px-3 py-2 text-xs font-semibold text-white hover:bg-medicore-700"
          >
            <Plus className="h-3.5 w-3.5" /> Record Vitals
          </button>
          <button
            type="button"
            onClick={() => openModalWithFilter(setNoteModalOpen)}
            className="inline-flex items-center gap-1 rounded-lg bg-teal-600 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-700"
          >
            <Plus className="h-3.5 w-3.5" /> SOAP Note
          </button>
          <button
            type="button"
            onClick={() => openModalWithFilter(setDiagnosisModalOpen)}
            className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
          >
            <Plus className="h-3.5 w-3.5" /> ICD-10 Diagnosis
          </button>
          <button
            type="button"
            onClick={() => openModalWithFilter(setAllergyModalOpen)}
            className="inline-flex items-center gap-1 rounded-lg bg-rose-600 px-3 py-2 text-xs font-semibold text-white hover:bg-rose-700"
          >
            <Plus className="h-3.5 w-3.5" /> Add Allergy
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {tab === "vitals" && (
        <DataTable title="Patient Vital Signs" columns={vitalCols} data={vitals} loading={loading} />
      )}
      {tab === "notes" && (
        <DataTable title="SOAP Clinical Notes" columns={noteCols} data={notes} loading={loading} />
      )}
      {tab === "diagnoses" && (
        <DataTable title="ICD-10 Diagnoses" columns={diagnosisCols} data={diagnoses} loading={loading} />
      )}
      {tab === "allergies" && (
        <DataTable title="Recorded Allergies" columns={allergyCols} data={allergies} loading={loading} />
      )}

      {/* Record Vitals Modal */}
      <Modal open={vitalModalOpen} title="Record Patient Vitals" onClose={() => setVitalModalOpen(false)}>
        <form onSubmit={recordVitals} className="grid grid-cols-2 gap-4">
          <select
            required
            value={vitalForm.patient}
            onChange={(e) => setVitalForm({ ...vitalForm, patient: e.target.value })}
            className="col-span-2 rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Patient...</option>
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.mrn} — {p.first_name} {p.last_name}
              </option>
            ))}
          </select>
          <label className="text-xs text-slate-600">
            Temp (°C)
            <input
              type="number"
              step="0.1"
              value={vitalForm.temperature_c}
              onChange={(e) => setVitalForm({ ...vitalForm, temperature_c: Number(e.target.value) })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs text-slate-600">
            Heart Rate (bpm)
            <input
              type="number"
              value={vitalForm.heart_rate_bpm}
              onChange={(e) => setVitalForm({ ...vitalForm, heart_rate_bpm: Number(e.target.value) })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs text-slate-600">
            Systolic BP
            <input
              type="number"
              value={vitalForm.systolic_bp}
              onChange={(e) => setVitalForm({ ...vitalForm, systolic_bp: Number(e.target.value) })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs text-slate-600">
            Diastolic BP
            <input
              type="number"
              value={vitalForm.diastolic_bp}
              onChange={(e) => setVitalForm({ ...vitalForm, diastolic_bp: Number(e.target.value) })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs text-slate-600">
            Respiratory Rate
            <input
              type="number"
              value={vitalForm.respiratory_rate}
              onChange={(e) => setVitalForm({ ...vitalForm, respiratory_rate: Number(e.target.value) })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs text-slate-600">
            SpO2 (%)
            <input
              type="number"
              min={0}
              max={100}
              value={vitalForm.spo2_pct}
              onChange={(e) => setVitalForm({ ...vitalForm, spo2_pct: Number(e.target.value) })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs text-slate-600">
            Weight (kg)
            <input
              type="number"
              step="0.1"
              value={vitalForm.weight_kg}
              onChange={(e) => setVitalForm({ ...vitalForm, weight_kg: Number(e.target.value) })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs text-slate-600">
            Height (cm)
            <input
              type="number"
              step="0.1"
              value={vitalForm.height_cm}
              onChange={(e) => setVitalForm({ ...vitalForm, height_cm: Number(e.target.value) })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <div className="col-span-2 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setVitalModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Save Vitals
            </button>
          </div>
        </form>
      </Modal>

      {/* SOAP Clinical Note Modal */}
      <Modal open={noteModalOpen} title="Create SOAP Clinical Note" onClose={() => setNoteModalOpen(false)}>
        <form onSubmit={createNote} className="space-y-3">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <label className="text-xs font-medium text-slate-700">
              Patient *
              <select
                required
                value={noteForm.patient}
                onChange={(e) => setNoteForm({ ...noteForm, patient: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="">Select Patient...</option>
                {patients.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.mrn} — {p.first_name} {p.last_name}
                  </option>
                ))}
              </select>
            </label>
            <label className="text-xs font-medium text-slate-700">
              Note Type
              <select
                value={noteForm.note_type}
                onChange={(e) => setNoteForm({ ...noteForm, note_type: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="SOAP">SOAP Note</option>
                <option value="PROGRESS">Progress Note</option>
                <option value="CONSULT">Consultation Note</option>
                <option value="PROCEDURE">Procedure Note</option>
              </select>
            </label>
          </div>
          <label className="block text-xs font-medium text-slate-700">
            Encounter Ref (Optional)
            <input
              placeholder="e.g. OPD-20261209-..."
              value={noteForm.encounter_ref}
              onChange={(e) => setNoteForm({ ...noteForm, encounter_ref: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="block text-xs font-medium text-slate-700">
            Subjective (S)
            <textarea
              rows={2}
              placeholder="Patient symptoms, history of present illness..."
              value={noteForm.subjective}
              onChange={(e) => setNoteForm({ ...noteForm, subjective: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="block text-xs font-medium text-slate-700">
            Objective (O)
            <textarea
              rows={2}
              placeholder="Physical exam findings, vital signs, labs..."
              value={noteForm.objective}
              onChange={(e) => setNoteForm({ ...noteForm, objective: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="block text-xs font-medium text-slate-700">
            Assessment (A) *
            <textarea
              required
              rows={2}
              placeholder="Clinical assessment & differential..."
              value={noteForm.assessment}
              onChange={(e) => setNoteForm({ ...noteForm, assessment: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="block text-xs font-medium text-slate-700">
            Plan (P) *
            <textarea
              required
              rows={2}
              placeholder="Diagnostic orders, medications, follow-up..."
              value={noteForm.plan}
              onChange={(e) => setNoteForm({ ...noteForm, plan: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setNoteModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white">
              Save Draft Note
            </button>
          </div>
        </form>
      </Modal>

      {/* ICD-10 Diagnosis Modal */}
      <Modal
        open={diagnosisModalOpen}
        title="Add ICD-10 Diagnosis"
        onClose={() => setDiagnosisModalOpen(false)}
      >
        <form onSubmit={createDiagnosis} className="space-y-3">
          <label className="block text-xs font-medium text-slate-700">
            Patient *
            <select
              required
              value={diagnosisForm.patient}
              onChange={(e) => setDiagnosisForm({ ...diagnosisForm, patient: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">Select Patient...</option>
              {patients.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.mrn} — {p.first_name} {p.last_name}
                </option>
              ))}
            </select>
          </label>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <label className="text-xs font-medium text-slate-700">
              ICD-10 Code
              <input
                placeholder="e.g. J18.9"
                value={diagnosisForm.icd10_code}
                onChange={(e) => setDiagnosisForm({ ...diagnosisForm, icd10_code: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </label>
            <label className="text-xs font-medium text-slate-700">
              Diagnosis Type
              <select
                value={diagnosisForm.diagnosis_type}
                onChange={(e) => setDiagnosisForm({ ...diagnosisForm, diagnosis_type: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="PRIMARY">Primary</option>
                <option value="SECONDARY">Secondary</option>
                <option value="DIFFERENTIAL">Differential</option>
                <option value="RULE_OUT">Rule Out</option>
              </select>
            </label>
            <label className="text-xs font-medium text-slate-700">
              Clinical Status
              <select
                value={diagnosisForm.status}
                onChange={(e) => setDiagnosisForm({ ...diagnosisForm, status: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="ACTIVE">Active</option>
                <option value="CHRONIC">Chronic</option>
                <option value="RESOLVED">Resolved</option>
              </select>
            </label>
          </div>
          <label className="block text-xs font-medium text-slate-700">
            Description *
            <input
              required
              placeholder="e.g. Community-acquired pneumonia, unspecified"
              value={diagnosisForm.description}
              onChange={(e) => setDiagnosisForm({ ...diagnosisForm, description: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="block text-xs font-medium text-slate-700">
            Clinical Notes
            <textarea
              rows={2}
              placeholder="Supporting findings..."
              value={diagnosisForm.notes}
              onChange={(e) => setDiagnosisForm({ ...diagnosisForm, notes: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setDiagnosisModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white">
              Save Diagnosis
            </button>
          </div>
        </form>
      </Modal>

      {/* Allergy Modal */}
      <Modal open={allergyModalOpen} title="Record Patient Allergy" onClose={() => setAllergyModalOpen(false)}>
        <form onSubmit={createAllergy} className="space-y-3">
          <label className="block text-xs font-medium text-slate-700">
            Patient *
            <select
              required
              value={allergyForm.patient}
              onChange={(e) => setAllergyForm({ ...allergyForm, patient: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">Select Patient...</option>
              {patients.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.mrn} — {p.first_name} {p.last_name}
                </option>
              ))}
            </select>
          </label>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <label className="text-xs font-medium text-slate-700">
              Allergen *
              <input
                required
                placeholder="e.g. Penicillin, Peanuts, Latex"
                value={allergyForm.allergen}
                onChange={(e) => setAllergyForm({ ...allergyForm, allergen: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </label>
            <label className="text-xs font-medium text-slate-700">
              Allergy Type
              <select
                value={allergyForm.allergy_type}
                onChange={(e) => setAllergyForm({ ...allergyForm, allergy_type: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="DRUG">Drug / Medication</option>
                <option value="FOOD">Food</option>
                <option value="ENVIRONMENTAL">Environmental</option>
                <option value="LATEX">Latex</option>
                <option value="OTHER">Other</option>
              </select>
            </label>
            <label className="text-xs font-medium text-slate-700">
              Severity
              <select
                value={allergyForm.severity}
                onChange={(e) => setAllergyForm({ ...allergyForm, severity: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="MILD">Mild</option>
                <option value="MODERATE">Moderate</option>
                <option value="SEVERE">Severe</option>
                <option value="LIFE_THREATENING">Life Threatening</option>
              </select>
            </label>
            <label className="text-xs font-medium text-slate-700">
              Status
              <select
                value={allergyForm.status}
                onChange={(e) => setAllergyForm({ ...allergyForm, status: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="ACTIVE">Active</option>
                <option value="INACTIVE">Inactive</option>
                <option value="RESOLVED">Resolved</option>
              </select>
            </label>
          </div>
          <label className="block text-xs font-medium text-slate-700">
            Onset Date (Optional)
            <input
              type="date"
              value={allergyForm.onset_date}
              onChange={(e) => setAllergyForm({ ...allergyForm, onset_date: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="block text-xs font-medium text-slate-700">
            Reaction Details
            <textarea
              rows={2}
              placeholder="e.g. Urticaria, anaphylaxis, bronchospasm..."
              value={allergyForm.reaction}
              onChange={(e) => setAllergyForm({ ...allergyForm, reaction: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setAllergyModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-rose-600 px-4 py-2 text-sm font-semibold text-white">
              Save Allergy
            </button>
          </div>
        </form>
      </Modal>

      {/* View SOAP Note Detail Modal */}
      <Modal
        open={Boolean(viewNote)}
        title={viewNote ? `${viewNote.note_type} Note — ${viewNote.patient_name || viewNote.patient}` : "Clinical Note"}
        onClose={() => setViewNote(null)}
      >
        {viewNote && (
          <div className="space-y-3 text-sm">
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Author: {viewNote.author_name || "Clinician"}</span>
              <StatusBadge status={viewNote.is_signed ? "VERIFIED" : "PENDING"} />
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <div className="text-xs font-semibold uppercase text-slate-500">Subjective</div>
              <p className="mt-1 whitespace-pre-wrap text-slate-800">{viewNote.subjective || "—"}</p>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <div className="text-xs font-semibold uppercase text-slate-500">Objective</div>
              <p className="mt-1 whitespace-pre-wrap text-slate-800">{viewNote.objective || "—"}</p>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <div className="text-xs font-semibold uppercase text-slate-500">Assessment</div>
              <p className="mt-1 whitespace-pre-wrap text-slate-800">{viewNote.assessment || "—"}</p>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <div className="text-xs font-semibold uppercase text-slate-500">Plan</div>
              <p className="mt-1 whitespace-pre-wrap text-slate-800">{viewNote.plan || "—"}</p>
            </div>
            {!viewNote.is_signed && (
              <div className="flex justify-end pt-2">
                <button
                  type="button"
                  onClick={async () => {
                    await signNote(viewNote.id);
                    setViewNote(null);
                  }}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-4 py-2 text-xs font-semibold text-white"
                >
                  <CheckCircle2 className="h-4 w-4" /> Sign & Lock Note
                </button>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};

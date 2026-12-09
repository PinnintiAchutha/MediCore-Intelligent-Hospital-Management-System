import React, { useEffect, useState } from "react";
import { Download, FileText, Plus } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { PageHeader } from "../../components/PageHeader";
import { StatusBadge } from "../../components/StatusBadge";

export const IpdChartConsole: React.FC = () => {
  const [admissions, setAdmissions] = useState<Array<Record<string, unknown>>>([]);
  const [rounds, setRounds] = useState<Array<Record<string, unknown>>>([]);
  const [discharges, setDischarges] = useState<Array<Record<string, unknown>>>([]);
  const [doctors, setDoctors] = useState<Array<{ id: string; doctor_name?: string }>>([]);
  const [loading, setLoading] = useState(true);
  const [roundModal, setRoundModal] = useState(false);
  const [roundForm, setRoundForm] = useState({ admission: "", doctor: "", clinical_status: "STABLE", observations: "", orders_summary: "" });

  const loadAll = async () => {
    setLoading(true);
    try {
      const [a, r, d, docs] = await Promise.all([
        api.get("/ipd/admissions/"),
        api.get("/ipd/round-notes/"),
        api.get("/ipd/discharge-summaries/"),
        api.get("/doctors/doctors/?page_size=50"),
      ]);
      setAdmissions(a.data.results ?? []);
      setRounds(r.data.results ?? []);
      setDischarges(d.data.results ?? []);
      setDoctors(docs.data.results ?? []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const addRound = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/ipd/round-notes/", roundForm);
    setRoundModal(false);
    loadAll();
  };

  const finalizeDischarge = async (id: string) => {
    await api.post(`/ipd/discharge-summaries/${id}/finalize/`);
    loadAll();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="IPD Inpatient Rounds & Discharge Console"
        subtitle="Record daily physician progress rounds and finalize PDF discharge summaries"
        actions={
          <button type="button" onClick={() => setRoundModal(true)} className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3.5 py-2 text-xs font-semibold text-white">
            <Plus className="h-4 w-4" /> Log Round Note
          </button>
        }
      />

      <DataTable
        title="IPD Round Notes"
        loading={loading}
        data={rounds}
        columns={[
          { key: "clinical_status", header: "Status", render: (r) => <StatusBadge status={String(r.clinical_status)} /> },
          { key: "observations", header: "Observations" },
          { key: "orders_summary", header: "Orders" },
        ]}
      />

      <DataTable
        title="Discharge Summaries"
        loading={loading}
        data={discharges}
        columns={[
          { key: "patient_name", header: "Patient" },
          { key: "discharge_disposition", header: "Disposition" },
          { key: "final_diagnosis", header: "Final Diagnosis" },
          {
            key: "actions",
            header: "Actions",
            render: (r) => (
              <div className="flex gap-2">
                {!r.is_finalized && (
                  <button type="button" onClick={() => finalizeDischarge(String(r.id))} className="rounded bg-medicore-600 px-2.5 py-1 text-xs font-semibold text-white">
                    Finalize
                  </button>
                )}
                <a href={`/api/v1/ipd/discharge-summaries/${r.id}/download_summary/`} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs">
                  <Download className="h-3.5 w-3.5" /> PDF
                </a>
              </div>
            ),
          },
        ]}
      />

      <Modal open={roundModal} title="Add IPD Physician Round Note" onClose={() => setRoundModal(false)}>
        <form onSubmit={addRound} className="space-y-3">
          <select required value={roundForm.admission} onChange={(e) => setRoundForm({ ...roundForm, admission: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
            <option value="">Select Admission...</option>
            {admissions.map((a) => <option key={String(a.id)} value={String(a.id)}>{String(a.admission_number)} — {String(a.patient_name || "")}</option>)}
          </select>
          <select required value={roundForm.doctor} onChange={(e) => setRoundForm({ ...roundForm, doctor: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
            <option value="">Select Doctor...</option>
            {doctors.map((d) => <option key={d.id} value={d.id}>{d.doctor_name || d.id}</option>)}
          </select>
          <input required placeholder="Clinical Status (e.g. STABLE)" value={roundForm.clinical_status} onChange={(e) => setRoundForm({ ...roundForm, clinical_status: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          <textarea required placeholder="Round Observations" value={roundForm.observations} onChange={(e) => setRoundForm({ ...roundForm, observations: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          <div className="flex justify-end"><button type="submit" className="inline-flex items-center gap-1 rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white"><FileText className="h-4 w-4" /> Save Round</button></div>
        </form>
      </Modal>
    </div>
  );
};

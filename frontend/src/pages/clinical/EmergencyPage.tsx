import React, { useEffect, useState } from "react";
import { Activity, Plus } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { PageHeader } from "../../components/PageHeader";
import { StatusBadge } from "../../components/StatusBadge";

export const EmergencyPage: React.FC = () => {
  const [visits, setVisits] = useState<Array<Record<string, unknown>>>([]);
  const [triage, setTriage] = useState<Array<Record<string, unknown>>>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [triageModalOpen, setTriageModalOpen] = useState(false);
  const [form, setForm] = useState({
    temporary_name: "",
    arrival_mode: "AMBULANCE",
    chief_complaint: "",
  });
  const [triageForm, setTriageForm] = useState({
    emergency_visit: "",
    esi_level: 2,
    pain_score: 6,
    red_flags: "",
    triage_notes: "",
  });

  const loadData = async () => {
    setLoading(true);
    try {
      const [v, t] = await Promise.all([api.get("/emergency/visits/"), api.get("/emergency/triage/")]);
      setVisits(v.data.results ?? []);
      setTriage(t.data.results ?? []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const createVisit = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/emergency/visits/", form);
    setModalOpen(false);
    setForm({ temporary_name: "", arrival_mode: "AMBULANCE", chief_complaint: "" });
    loadData();
  };

  const createTriage = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/emergency/triage/", triageForm);
    setTriageModalOpen(false);
    setTriageForm({ emergency_visit: "", esi_level: 2, pain_score: 6, red_flags: "", triage_notes: "" });
    loadData();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Emergency Department & ESI Triage"
        subtitle="Rapid intake, Emergency Severity Index (1-5) triage scoring, and disposition"
        actions={
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setTriageModalOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-amber-600 px-3.5 py-2 text-xs font-semibold text-white"
            >
              <Activity className="h-4 w-4" /> Record Triage
            </button>
            <button
              type="button"
              onClick={() => setModalOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white"
            >
              <Plus className="h-4 w-4" /> Log ER Arrival
            </button>
          </div>
        }
      />

      <DataTable
        title="Emergency Department (ER) Intake"
        loading={loading}
        data={visits}
        columns={[
          { key: "er_number", header: "ER #" },
          {
            key: "patient_display",
            header: "Patient / Temp Name",
            render: (r) => String(r.patient_name || r.temporary_name || "Unknown"),
          },
          { key: "arrival_mode", header: "Arrival Mode" },
          { key: "chief_complaint", header: "Chief Complaint" },
          { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
        ]}
      />

      <DataTable
        title="ESI Triage Assessments"
        loading={loading}
        data={triage}
        columns={[
          {
            key: "esi_level",
            header: "ESI Level",
            render: (r) => <StatusBadge status={Number(r.esi_level) <= 2 ? "CRITICAL" : "ACTIVE"} />,
          },
          { key: "pain_score", header: "Pain (0-10)" },
          { key: "red_flags", header: "Red Flags" },
          { key: "triage_notes", header: "Notes" },
        ]}
      />

      <Modal open={modalOpen} title="Log Emergency Arrival" onClose={() => setModalOpen(false)}>
        <form onSubmit={createVisit} className="space-y-4">
          <input
            required
            placeholder="Patient Name / John Doe Identifier"
            value={form.temporary_name}
            onChange={(e) => setForm({ ...form, temporary_name: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <select
            value={form.arrival_mode}
            onChange={(e) => setForm({ ...form, arrival_mode: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="AMBULANCE">Ambulance</option>
            <option value="WALK_IN">Walk-In</option>
            <option value="POLICE">Police</option>
            <option value="HELICOPTER">Air Ambulance</option>
          </select>
          <textarea
            required
            placeholder="Chief complaint / trauma details"
            value={form.chief_complaint}
            onChange={(e) => setForm({ ...form, chief_complaint: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex justify-end">
            <button type="submit" className="rounded-lg bg-rose-600 px-4 py-2 text-sm font-semibold text-white">
              Register ER Visit
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={triageModalOpen} title="Record ESI Triage Assessment" onClose={() => setTriageModalOpen(false)}>
        <form onSubmit={createTriage} className="space-y-4">
          <select
            required
            value={triageForm.emergency_visit}
            onChange={(e) => setTriageForm({ ...triageForm, emergency_visit: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select ER Visit...</option>
            {visits.map((v) => (
              <option key={String(v.id)} value={String(v.id)}>
                {String(v.er_number)} — {String(v.patient_name || v.temporary_name)}
              </option>
            ))}
          </select>
          <div className="grid grid-cols-2 gap-3">
            <select
              value={triageForm.esi_level}
              onChange={(e) => setTriageForm({ ...triageForm, esi_level: Number(e.target.value) })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value={1}>ESI 1 — Resuscitation</option>
              <option value={2}>ESI 2 — Emergent</option>
              <option value={3}>ESI 3 — Urgent</option>
              <option value={4}>ESI 4 — Less Urgent</option>
              <option value={5}>ESI 5 — Non-Urgent</option>
            </select>
            <input
              type="number"
              min={0}
              max={10}
              placeholder="Pain (0-10)"
              value={triageForm.pain_score}
              onChange={(e) => setTriageForm({ ...triageForm, pain_score: Number(e.target.value) })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <input
            placeholder="Red Flags (e.g. Chest pain, SpO2 < 90%)"
            value={triageForm.red_flags}
            onChange={(e) => setTriageForm({ ...triageForm, red_flags: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <textarea
            placeholder="Triage Notes"
            value={triageForm.triage_notes}
            onChange={(e) => setTriageForm({ ...triageForm, triage_notes: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex justify-end">
            <button type="submit" className="rounded-lg bg-amber-600 px-4 py-2 text-sm font-semibold text-white">
              Save Triage
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { PageHeader } from "../../components/PageHeader";
import { StatusBadge } from "../../components/StatusBadge";

export const SurgeryPage: React.FC = () => {
  const [theatres, setTheatres] = useState<Array<Record<string, unknown>>>([]);
  const [surgeries, setSurgeries] = useState<Array<Record<string, unknown>>>([]);
  const [patients, setPatients] = useState<Array<{ id: string; mrn: string; first_name: string; last_name: string }>>([]);
  const [doctors, setDoctors] = useState<Array<{ id: string; doctor_name?: string }>>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({
    patient: "",
    lead_surgeon: "",
    anesthesiologist_name: "Dr. Meera Iyer",
    operation_theatre: "",
    procedure_name: "",
    scheduled_start: new Date(Date.now() + 3600000).toISOString().slice(0, 16),
    scheduled_end: new Date(Date.now() + 10800000).toISOString().slice(0, 16),
    estimated_cost: "25000",
  });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [t, s, p, d] = await Promise.all([
        api.get("/surgery/theatres/"),
        api.get("/surgery/schedules/"),
        api.get("/patients/patients/?page_size=50"),
        api.get("/doctors/doctors/?page_size=50"),
      ]);
      setTheatres(t.data.results ?? []);
      setSurgeries(s.data.results ?? []);
      setPatients(p.data.results ?? []);
      setDoctors(d.data.results ?? []);
    } catch {
      setError("Failed to load Operation Theatre & Surgery schedules.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const surgeryAction = async (id: string, action: string) => {
    await api.post(`/surgery/schedules/${id}/${action}/`, {});
    loadData();
  };

  const scheduleSurgery = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/surgery/schedules/", {
        ...form,
        scheduled_start: new Date(form.scheduled_start).toISOString(),
        scheduled_end: new Date(form.scheduled_end).toISOString(),
      });
      setModalOpen(false);
      loadData();
    } catch {
      setError("Could not schedule surgery (verify OT slot availability).");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Operation Theatre & Surgery Scheduling"
        subtitle="Conflict-checked OT booking, pre-op verification, intra-op tracking, and post-op sterilization"
        actions={
          <button
            type="button"
            onClick={() => setModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3.5 py-2 text-xs font-semibold text-white"
          >
            <Plus className="h-4 w-4" /> Schedule Surgery
          </button>
        }
      />

      <DataTable
        title="Surgery Schedules & Pre-Op / Post-Op Lifecycle"
        loading={loading}
        error={error}
        data={surgeries}
        columns={[
          { key: "surgery_number", header: "Surgery #" },
          { key: "patient_name", header: "Patient" },
          { key: "procedure_name", header: "Procedure" },
          { key: "theatre_name", header: "OT" },
          { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
          {
            key: "actions",
            header: "Actions",
            render: (r) => (
              <div className="flex gap-1.5">
                {r.status === "SCHEDULED" && (
                  <button
                    type="button"
                    onClick={() => surgeryAction(String(r.id), "complete_pre_op")}
                    className="rounded bg-indigo-600 px-2.5 py-1 text-xs font-semibold text-white"
                  >
                    Pre-Op Done
                  </button>
                )}
                {(r.status === "SCHEDULED" || r.status === "PRE_OP") && (
                  <button
                    type="button"
                    onClick={() => surgeryAction(String(r.id), "start_surgery")}
                    className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white"
                  >
                    Start OT
                  </button>
                )}
                {r.status === "IN_PROGRESS" && (
                  <button
                    type="button"
                    onClick={() => surgeryAction(String(r.id), "complete_surgery")}
                    className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white"
                  >
                    Complete
                  </button>
                )}
              </div>
            ),
          },
        ]}
      />

      <DataTable
        title="Operation Theatres"
        loading={loading}
        data={theatres}
        columns={[
          { key: "code", header: "Code" },
          { key: "name", header: "Theatre Name" },
          { key: "theatre_type", header: "Specialty" },
          { key: "floor", header: "Floor" },
          { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
        ]}
      />

      <Modal open={modalOpen} title="Schedule Surgical Procedure" onClose={() => setModalOpen(false)}>
        <form onSubmit={scheduleSurgery} className="space-y-4">
          <select
            required
            value={form.patient}
            onChange={(e) => setForm({ ...form, patient: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Patient...</option>
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.mrn} — {p.first_name} {p.last_name}
              </option>
            ))}
          </select>
          <div className="grid grid-cols-2 gap-3">
            <select
              required
              value={form.lead_surgeon}
              onChange={(e) => setForm({ ...form, lead_surgeon: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">Select Lead Surgeon...</option>
              {doctors.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.doctor_name || d.id}
                </option>
              ))}
            </select>
            <select
              required
              value={form.operation_theatre}
              onChange={(e) => setForm({ ...form, operation_theatre: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">Select OT...</option>
              {theatres.map((ot) => (
                <option key={String(ot.id)} value={String(ot.id)}>
                  {String(ot.code)} — {String(ot.name)}
                </option>
              ))}
            </select>
          </div>
          <input
            required
            placeholder="Procedure Name"
            value={form.procedure_name}
            onChange={(e) => setForm({ ...form, procedure_name: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="grid grid-cols-2 gap-3">
            <input
              type="datetime-local"
              required
              value={form.scheduled_start}
              onChange={(e) => setForm({ ...form, scheduled_start: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="datetime-local"
              required
              value={form.scheduled_end}
              onChange={(e) => setForm({ ...form, scheduled_end: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end">
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Book Theatre
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

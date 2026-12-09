import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { PageHeader } from "../../components/PageHeader";
import { StatusBadge } from "../../components/StatusBadge";
import { Tabs } from "../../components/Tabs";

export const EncountersPage: React.FC = () => {
  const [tab, setTab] = useState<"opd" | "ipd" | "discharge">("opd");
  const [opd, setOpd] = useState<Array<Record<string, unknown>>>([]);
  const [ipd, setIpd] = useState<Array<Record<string, unknown>>>([]);
  const [discharges, setDischarges] = useState<Array<Record<string, unknown>>>([]);
  const [patients, setPatients] = useState<Array<{ id: string; mrn: string; first_name: string; last_name: string }>>([]);
  const [doctors, setDoctors] = useState<Array<{ id: string; doctor_name?: string; department: string }>>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [opdModal, setOpdModal] = useState(false);
  const [ipdModal, setIpdModal] = useState(false);
  const [opdForm, setOpdForm] = useState({ patient: "", doctor: "", department: "", chief_complaint: "" });
  const [ipdForm, setIpdForm] = useState({
    patient: "",
    attending_doctor: "",
    department: "",
    admission_type: "ELECTIVE",
    admission_reason: "",
  });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [o, i, d, pts, docs] = await Promise.all([
        api.get("/opd/visits/"),
        api.get("/ipd/admissions/"),
        api.get("/ipd/discharge-summaries/"),
        api.get("/patients/patients/?page_size=50"),
        api.get("/doctors/doctors/?page_size=50"),
      ]);
      setOpd(o.data.results ?? []);
      setIpd(i.data.results ?? []);
      setDischarges(d.data.results ?? []);
      setPatients(pts.data.results ?? []);
      setDoctors(docs.data.results ?? []);
    } catch {
      setError("Failed to load encounters data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const opdAction = async (id: string, action: string) => {
    await api.post(`/opd/visits/${id}/${action}/`);
    loadData();
  };

  const finalizeDischarge = async (id: string) => {
    await api.post(`/ipd/discharge-summaries/${id}/finalize/`);
    loadData();
  };

  const createOpd = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/opd/visits/", opdForm);
    setOpdModal(false);
    setOpdForm({ patient: "", doctor: "", department: "", chief_complaint: "" });
    loadData();
  };

  const createIpd = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/ipd/admissions/", ipdForm);
    setIpdModal(false);
    setIpdForm({ patient: "", attending_doctor: "", department: "", admission_type: "ELECTIVE", admission_reason: "" });
    loadData();
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="OPD, IPD & Discharge Encounters"
        subtitle="Manage outpatient consultations, inpatient admissions, and bed-releasing discharges"
        actions={
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setOpdModal(true)}
              className="inline-flex items-center gap-1 rounded-lg bg-medicore-600 px-3 py-2 text-xs font-semibold text-white"
            >
              <Plus className="h-4 w-4" /> New OPD Visit
            </button>
            <button
              type="button"
              onClick={() => setIpdModal(true)}
              className="inline-flex items-center gap-1 rounded-lg bg-teal-600 px-3 py-2 text-xs font-semibold text-white"
            >
              <Plus className="h-4 w-4" /> Admit IPD
            </button>
          </div>
        }
      />

      <Tabs
        activeKey={tab}
        onChange={(k) => setTab(k as "opd" | "ipd" | "discharge")}
        tabs={[
          { key: "opd", label: "OPD Visits", badge: opd.length },
          { key: "ipd", label: "IPD Admissions", badge: ipd.length },
          { key: "discharge", label: "Discharge Summaries", badge: discharges.length },
        ]}
      />

      {tab === "opd" && (
        <DataTable
          title="Outpatient Department (OPD) Visits"
          loading={loading}
          error={error}
          data={opd}
          columns={[
            { key: "visit_number", header: "Visit #" },
            { key: "patient_name", header: "Patient" },
            { key: "doctor_name", header: "Doctor" },
            { key: "chief_complaint", header: "Chief Complaint" },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
            {
              key: "actions",
              header: "Actions",
              render: (r) => (
                <div className="flex gap-1.5">
                  {(r.status === "REGISTERED" || r.status === "WAITING") && (
                    <button
                      type="button"
                      onClick={() => opdAction(String(r.id), "start_consultation")}
                      className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white"
                    >
                      Start Consult
                    </button>
                  )}
                  {r.status === "IN_CONSULTATION" && (
                    <button
                      type="button"
                      onClick={() => opdAction(String(r.id), "complete_consultation")}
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
      )}

      {tab === "ipd" && (
        <DataTable
          title="Inpatient Department (IPD) Admissions"
          loading={loading}
          error={error}
          data={ipd}
          columns={[
            { key: "admission_number", header: "Admission #" },
            { key: "patient_name", header: "Patient" },
            { key: "doctor_name", header: "Attending Doctor" },
            { key: "ward_name", header: "Ward" },
            { key: "bed_number", header: "Bed" },
            { key: "admission_type", header: "Type" },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
          ]}
        />
      )}

      {tab === "discharge" && (
        <DataTable
          title="IPD Discharge Management"
          loading={loading}
          error={error}
          data={discharges}
          columns={[
            { key: "patient_name", header: "Patient" },
            { key: "discharge_disposition", header: "Disposition" },
            { key: "final_diagnosis", header: "Final Diagnosis" },
            {
              key: "is_finalized",
              header: "Finalized",
              render: (r) =>
                r.is_finalized ? (
                  <StatusBadge status="COMPLETED" />
                ) : (
                  <button
                    type="button"
                    onClick={() => finalizeDischarge(String(r.id))}
                    className="rounded bg-medicore-600 px-2.5 py-1 text-xs font-semibold text-white"
                  >
                    Finalize Discharge
                  </button>
                ),
            },
          ]}
        />
      )}

      <Modal open={opdModal} title="Register OPD Visit" onClose={() => setOpdModal(false)}>
        <form onSubmit={createOpd} className="space-y-4">
          <select
            required
            value={opdForm.patient}
            onChange={(e) => setOpdForm({ ...opdForm, patient: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Patient...</option>
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.mrn} — {p.first_name} {p.last_name}
              </option>
            ))}
          </select>
          <select
            required
            value={opdForm.doctor}
            onChange={(e) => {
              const d = doctors.find((x) => x.id === e.target.value);
              setOpdForm({ ...opdForm, doctor: e.target.value, department: d?.department || "" });
            }}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Doctor...</option>
            {doctors.map((d) => (
              <option key={d.id} value={d.id}>
                {d.doctor_name || d.id}
              </option>
            ))}
          </select>
          <textarea
            required
            placeholder="Chief Complaint"
            value={opdForm.chief_complaint}
            onChange={(e) => setOpdForm({ ...opdForm, chief_complaint: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex justify-end gap-2">
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Create OPD Visit
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={ipdModal} title="Admit Inpatient (IPD)" onClose={() => setIpdModal(false)}>
        <form onSubmit={createIpd} className="space-y-4">
          <select
            required
            value={ipdForm.patient}
            onChange={(e) => setIpdForm({ ...ipdForm, patient: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Patient...</option>
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.mrn} — {p.first_name} {p.last_name}
              </option>
            ))}
          </select>
          <select
            required
            value={ipdForm.attending_doctor}
            onChange={(e) => {
              const d = doctors.find((x) => x.id === e.target.value);
              setIpdForm({ ...ipdForm, attending_doctor: e.target.value, department: d?.department || "" });
            }}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Attending Doctor...</option>
            {doctors.map((d) => (
              <option key={d.id} value={d.id}>
                {d.doctor_name || d.id}
              </option>
            ))}
          </select>
          <select
            value={ipdForm.admission_type}
            onChange={(e) => setIpdForm({ ...ipdForm, admission_type: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="ELECTIVE">Elective</option>
            <option value="EMERGENCY">Emergency</option>
            <option value="TRANSFER">Transfer</option>
            <option value="OBSERVATION">Observation</option>
          </select>
          <textarea
            required
            placeholder="Admission Reason"
            value={ipdForm.admission_reason}
            onChange={(e) => setIpdForm({ ...ipdForm, admission_reason: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex justify-end gap-2">
            <button type="submit" className="rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white">
              Admit Patient
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

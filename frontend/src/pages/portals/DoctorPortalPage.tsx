import React, { useEffect, useState } from "react";
import { Activity, CalendarClock, FileText, Stethoscope } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { PageHeader } from "../../components/PageHeader";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";

export const DoctorPortalPage: React.FC = () => {
  const [summary, setSummary] = useState<Record<string, unknown> | null>(null);
  const [appointments, setAppointments] = useState<Array<Record<string, unknown>>>([]);
  const [admissions, setAdmissions] = useState<Array<Record<string, unknown>>>([]);
  const [patients, setPatients] = useState<Array<{ id: string; mrn: string; first_name: string; last_name: string }>>([]);
  const [loading, setLoading] = useState(true);
  const [soapOpen, setSoapOpen] = useState(false);
  const [soapForm, setSoapForm] = useState({
    patient: "",
    note_type: "SOAP",
    subjective: "",
    objective: "",
    assessment: "",
    plan: "",
  });

  const loadPortal = async () => {
    setLoading(true);
    try {
      const [portalRes, apptRes, ipdRes, ptRes] = await Promise.all([
        api.get("/doctors/doctors/portal_summary/").catch(() => ({ data: {} })),
        api.get("/appointments/appointments/?page_size=20"),
        api.get("/ipd/admissions/?page_size=20"),
        api.get("/patients/patients/?page_size=50"),
      ]);
      setSummary(portalRes.data);
      setAppointments(apptRes.data.results ?? []);
      setAdmissions(ipdRes.data.results ?? []);
      setPatients(ptRes.data.results ?? []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPortal();
  }, []);

  const submitSoap = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/emr/clinical-notes/", soapForm);
    setSoapOpen(false);
    setSoapForm({ patient: "", note_type: "SOAP", subjective: "", objective: "", assessment: "", plan: "" });
    loadPortal();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Doctor Clinical Portal"
        subtitle="Manage today's appointments, active IPD inpatient rounds, and SOAP clinical notes"
        actions={
          <button
            type="button"
            onClick={() => setSoapOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3.5 py-2 text-xs font-semibold text-white"
          >
            <FileText className="h-4 w-4" /> Write SOAP Note
          </button>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Today's Appointments"
          value={Number((summary?.counts as Record<string, number> | undefined)?.appointments_today ?? appointments.length)}
          accent="blue"
          icon={<CalendarClock className="h-5 w-5" />}
        />
        <StatCard
          title="Active IPD Rounds"
          value={Number((summary?.counts as Record<string, number> | undefined)?.active_ipd ?? admissions.length)}
          accent="teal"
          icon={<Activity className="h-5 w-5" />}
        />
        <StatCard
          title="Scheduled Surgeries"
          value={Number((summary?.counts as Record<string, number> | undefined)?.upcoming_surgeries ?? 0)}
          accent="amber"
          icon={<Stethoscope className="h-5 w-5" />}
        />
        <StatCard
          title="OPD Visits"
          value={Number((summary?.counts as Record<string, number> | undefined)?.opd_today ?? 0)}
          accent="emerald"
          icon={<FileText className="h-5 w-5" />}
        />
      </div>

      <DataTable
        title="Consultation Queue"
        loading={loading}
        data={appointments}
        columns={[
          { key: "appointment_number", header: "Appt #" },
          { key: "patient_name", header: "Patient" },
          { key: "scheduled_date", header: "Date" },
          { key: "scheduled_time", header: "Time" },
          { key: "reason", header: "Reason" },
          { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
        ]}
      />

      <DataTable
        title="Active Inpatient (IPD) Roster"
        loading={loading}
        data={admissions}
        columns={[
          { key: "admission_number", header: "Admission #" },
          { key: "patient_name", header: "Patient" },
          { key: "ward_name", header: "Ward" },
          { key: "bed_number", header: "Bed" },
          { key: "admission_reason", header: "Reason" },
          { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
        ]}
      />

      <Modal open={soapOpen} title="Compose SOAP Clinical Note" onClose={() => setSoapOpen(false)}>
        <form onSubmit={submitSoap} className="space-y-3">
          <select
            required
            value={soapForm.patient}
            onChange={(e) => setSoapForm({ ...soapForm, patient: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Patient...</option>
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.mrn} — {p.first_name} {p.last_name}
              </option>
            ))}
          </select>
          <textarea
            required
            placeholder="Subjective (symptoms, history)"
            value={soapForm.subjective}
            onChange={(e) => setSoapForm({ ...soapForm, subjective: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <textarea
            required
            placeholder="Objective (exam, vitals, labs)"
            value={soapForm.objective}
            onChange={(e) => setSoapForm({ ...soapForm, objective: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <textarea
            required
            placeholder="Assessment"
            value={soapForm.assessment}
            onChange={(e) => setSoapForm({ ...soapForm, assessment: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <textarea
            required
            placeholder="Plan"
            value={soapForm.plan}
            onChange={(e) => setSoapForm({ ...soapForm, plan: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex justify-end">
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Save Note
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

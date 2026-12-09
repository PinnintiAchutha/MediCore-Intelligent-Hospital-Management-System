import React, { useEffect, useState } from "react";
import { Brain, Plus } from "lucide-react";
import { aiApi, api } from "../../api/client";
import { DataTable, type Column } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { PageHeader } from "../../components/PageHeader";
import { SearchFilterBar } from "../../components/SearchFilterBar";
import { StatusBadge } from "../../components/StatusBadge";

interface Appointment {
  id: string;
  appointment_number: string;
  patient_name?: string;
  doctor_name?: string;
  department_name?: string;
  scheduled_date: string;
  scheduled_time: string;
  visit_type: string;
  status: string;
  noshow_risk_score: number | null;
  queue_entry?: { token_number: number; queue_status: string } | null;
}

export const AppointmentsPage: React.FC = () => {
  const [items, setItems] = useState<Appointment[]>([]);
  const [patients, setPatients] = useState<Array<{ id: string; first_name: string; last_name: string; mrn: string }>>([]);
  const [doctors, setDoctors] = useState<Array<{ id: string; doctor_name?: string; specialization: string; department: string }>>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [aiRiskMessage, setAiRiskMessage] = useState<string | null>(null);
  const [form, setForm] = useState({
    patient: "",
    doctor: "",
    department: "",
    scheduled_date: new Date().toISOString().slice(0, 10),
    scheduled_time: "10:00",
    visit_type: "CONSULTATION",
    reason: "",
  });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const params: Record<string, string> = {};
      if (search) params.search = search;
      if (statusFilter) params.status = statusFilter;
      const [appts, pts, docs] = await Promise.all([
        api.get("/appointments/appointments/", { params }),
        api.get("/patients/patients/?page_size=50"),
        api.get("/doctors/doctors/?page_size=50"),
      ]);
      setItems(appts.data.results ?? []);
      setPatients(pts.data.results ?? []);
      setDoctors(docs.data.results ?? []);
    } catch {
      setError("Failed to load appointments.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [search, statusFilter]);

  const runAction = async (id: string, actionName: string) => {
    try {
      await api.post(`/appointments/appointments/${id}/${actionName}/`);
      loadData();
    } catch {
      setError(`Could not execute ${actionName}.`);
    }
  };

  const predictNoShowForAppt = async (appt: Appointment) => {
    setAiRiskMessage(null);
    try {
      const res = await aiApi.post("/predict/noshow", {
        appointment_id: appt.appointment_number,
        lead_time_days: 7,
        age: 40,
        previous_noshows: 1,
        previous_visits: 3,
        distance_km: 12,
        sms_reminder_sent: true,
        is_monday: false,
        morning_slot: true,
        rain_indicator: false,
        insurance_active: true,
      });
      const prob = (Number(res.data.no_show_probability) * 100).toFixed(1);
      setAiRiskMessage(
        `${appt.appointment_number}: No-Show Risk ${prob}% (${res.data.risk_tier}) — ${res.data.recommended_interventions?.[0] || ""}`
      );
      await api.patch(`/appointments/appointments/${appt.id}/`, {
        noshow_risk_score: res.data.no_show_probability,
      });
      loadData();
    } catch {
      setAiRiskMessage("AI service (port 8001) offline — start uvicorn to score appointment no-show risk.");
    }
  };

  const handleBook = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/appointments/appointments/", form);
      setModalOpen(false);
      loadData();
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Failed to schedule appointment (possible slot conflict).");
    }
  };

  const columns: Column<Appointment>[] = [
    { key: "appointment_number", header: "Appt #" },
    { key: "patient_name", header: "Patient" },
    { key: "doctor_name", header: "Doctor" },
    {
      key: "slot",
      header: "Date & Time",
      render: (r) => `${r.scheduled_date} ${r.scheduled_time}`,
    },
    {
      key: "queue",
      header: "Token",
      render: (r) => (r.queue_entry ? `#${r.queue_entry.token_number} (${r.queue_entry.queue_status})` : "-"),
    },
    {
      key: "noshow_risk_score",
      header: "No-Show Risk",
      render: (r) =>
        r.noshow_risk_score !== null ? `${(r.noshow_risk_score * 100).toFixed(0)}%` : "Unscored",
    },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions",
      header: "Workflow Actions",
      render: (r) => (
        <div className="flex flex-wrap gap-1.5">
          {r.status === "SCHEDULED" && (
            <button
              type="button"
              onClick={() => runAction(r.id, "check_in")}
              className="rounded bg-indigo-600 px-2 py-1 text-[11px] font-semibold text-white"
            >
              Check In
            </button>
          )}
          {r.status === "CHECKED_IN" && (
            <button
              type="button"
              onClick={() => runAction(r.id, "start")}
              className="rounded bg-blue-600 px-2 py-1 text-[11px] font-semibold text-white"
            >
              Start
            </button>
          )}
          {r.status === "IN_PROGRESS" && (
            <button
              type="button"
              onClick={() => runAction(r.id, "complete")}
              className="rounded bg-emerald-600 px-2 py-1 text-[11px] font-semibold text-white"
            >
              Complete
            </button>
          )}
          {r.status === "SCHEDULED" && (
            <button
              type="button"
              onClick={() => predictNoShowForAppt(r)}
              className="inline-flex items-center gap-1 rounded border border-medicore-300 bg-medicore-50 px-2 py-1 text-[11px] font-medium text-medicore-700"
            >
              <Brain className="h-3 w-3" /> AI Risk
            </button>
          )}
          {(r.status === "SCHEDULED" || r.status === "CHECKED_IN") && (
            <button
              type="button"
              onClick={() => runAction(r.id, "cancel")}
              className="rounded border border-slate-300 px-2 py-1 text-[11px] text-slate-700"
            >
              Cancel
            </button>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Appointment Scheduling & Patient Queue"
        subtitle="Conflict-checked scheduling, live queue tokens, and AI no-show risk scoring"
        actions={
          <button
            type="button"
            onClick={() => setModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3.5 py-2 text-xs font-semibold text-white"
          >
            <Plus className="h-4 w-4" /> Book Appointment
          </button>
        }
      />

      {aiRiskMessage && (
        <div className="rounded-xl border border-blue-200 bg-blue-50 px-4 py-3 text-xs font-medium text-blue-900">
          {aiRiskMessage}
        </div>
      )}

      <SearchFilterBar
        search={search}
        onSearchChange={setSearch}
        searchPlaceholder="Search appointment #, doctor, or reason..."
        filters={[
          {
            key: "status",
            label: "Status",
            value: statusFilter,
            onChange: setStatusFilter,
            options: [
              { label: "Scheduled", value: "SCHEDULED" },
              { label: "Checked In", value: "CHECKED_IN" },
              { label: "In Progress", value: "IN_PROGRESS" },
              { label: "Completed", value: "COMPLETED" },
              { label: "Cancelled", value: "CANCELLED" },
              { label: "No Show", value: "NO_SHOW" },
            ],
          },
        ]}
        onReset={() => {
          setSearch("");
          setStatusFilter("");
        }}
      />

      <DataTable title="Appointments" columns={columns} data={items} loading={loading} error={error} />

      <Modal open={modalOpen} title="Schedule Appointment" onClose={() => setModalOpen(false)}>
        <form onSubmit={handleBook} className="space-y-4">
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
          <select
            required
            value={form.doctor}
            onChange={(e) => {
              const doc = doctors.find((d) => d.id === e.target.value);
              setForm({ ...form, doctor: e.target.value, department: doc?.department || "" });
            }}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Doctor...</option>
            {doctors.map((d) => (
              <option key={d.id} value={d.id}>
                {d.doctor_name || d.id} ({d.specialization})
              </option>
            ))}
          </select>
          <div className="grid grid-cols-3 gap-3">
            <input
              type="date"
              required
              value={form.scheduled_date}
              onChange={(e) => setForm({ ...form, scheduled_date: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="time"
              required
              value={form.scheduled_time}
              onChange={(e) => setForm({ ...form, scheduled_time: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <select
              value={form.visit_type}
              onChange={(e) => setForm({ ...form, visit_type: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="CONSULTATION">Consultation</option>
              <option value="FOLLOW_UP">Follow-Up</option>
              <option value="PROCEDURE">Procedure</option>
              <option value="TELEHEALTH">Telehealth</option>
            </select>
          </div>
          <input
            placeholder="Reason for visit"
            value={form.reason}
            onChange={(e) => setForm({ ...form, reason: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setModalOpen(false)} className="rounded-lg border border-slate-300 px-4 py-2 text-sm">
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Confirm Booking
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

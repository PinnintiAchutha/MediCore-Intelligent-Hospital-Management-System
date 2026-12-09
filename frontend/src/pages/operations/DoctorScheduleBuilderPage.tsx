import React, { useEffect, useState } from "react";
import { CalendarClock, Clock, Plus } from "lucide-react";
import { api } from "../../api/client";
import { StatCard } from "../../components/StatCard";
import { DataTable, Column } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { StatusBadge } from "../../components/StatusBadge";

interface ScheduleRow {
  id: string;
  doctor: string;
  doctor_name?: string;
  day_of_week: number;
  start_time: string;
  end_time: string;
  slot_duration_minutes: number;
  room_number: string;
}

interface DoctorOption {
  id: string;
  full_name?: string;
  specialization: string;
}

interface SlotItem {
  time: string;
  room_number: string;
  is_available: boolean;
}

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

export const DoctorScheduleBuilderPage: React.FC = () => {
  const [schedules, setSchedules] = useState<ScheduleRow[]>([]);
  const [doctors, setDoctors] = useState<DoctorOption[]>([]);
  const [selectedDoctor, setSelectedDoctor] = useState("");
  const [previewDate, setPreviewDate] = useState(new Date().toISOString().slice(0, 10));
  const [slots, setSlots] = useState<SlotItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({
    doctor: "",
    day_of_week: 0,
    start_time: "09:00:00",
    end_time: "13:00:00",
    slot_duration_minutes: 15,
    room_number: "OPD-101",
  });

  const loadSchedules = async () => {
    setLoading(true);
    try {
      const [sRes, dRes] = await Promise.all([
        api.get("/doctors/schedules/?page_size=50"),
        api.get("/doctors/doctors/?page_size=50"),
      ]);
      const scheds: ScheduleRow[] = sRes.data?.results ?? sRes.data ?? [];
      const docs: DoctorOption[] = dRes.data?.results ?? dRes.data ?? [];
      setSchedules(Array.isArray(scheds) ? scheds : []);
      setDoctors(Array.isArray(docs) ? docs : []);
      if (docs.length > 0 && !selectedDoctor) {
        setSelectedDoctor(docs[0].id);
        setForm((prev) => ({ ...prev, doctor: docs[0].id }));
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadSchedules();
  }, []);

  const previewSlots = async () => {
    if (!selectedDoctor || !previewDate) return;
    const res = await api.get(
      `/appointments/appointments/available_slots/?doctor=${selectedDoctor}&date=${previewDate}`
    );
    setSlots(res.data?.slots ?? []);
  };

  const createSchedule = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/doctors/schedules/", form);
    setModalOpen(false);
    await loadSchedules();
  };

  const columns: Column<ScheduleRow>[] = [
    { key: "doctor_name", header: "Physician", render: (r) => r.doctor_name || r.doctor.slice(0, 8) },
    { key: "day_of_week", header: "Weekday", render: (r) => DAYS[r.day_of_week] ?? String(r.day_of_week) },
    { key: "window", header: "Hours", render: (r) => `${r.start_time} – ${r.end_time}` },
    { key: "slot_duration_minutes", header: "Slot (min)" },
    { key: "room_number", header: "Room" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Doctor Weekly Roster & Slot Preview</h1>
          <p className="text-sm text-slate-500">
            Configure weekly outpatient consultation templates and test real-time open slot computation
          </p>
        </div>
        <button
          type="button"
          onClick={() => setModalOpen(true)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3.5 py-2 text-xs font-semibold text-white"
        >
          <Plus className="h-4 w-4" /> Add Roster Block
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard title="Weekly Roster Blocks" value={schedules.length} accent="blue" icon={<CalendarClock className="h-5 w-5" />} />
        <StatCard title="Active Physicians" value={doctors.length} accent="teal" />
        <StatCard title="Previewed Slots" value={slots.length} accent="emerald" icon={<Clock className="h-5 w-5" />} />
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-sm font-semibold text-slate-900">Live Slot Availability Checker</h2>
        <div className="flex flex-wrap items-end gap-3">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Physician</label>
            <select
              aria-label="Select Physician"
              value={selectedDoctor}
              onChange={(e) => setSelectedDoctor(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            >
              {doctors.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.full_name || d.specialization}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Date</label>
            <input
              aria-label="Preview Date"
              type="date"
              value={previewDate}
              onChange={(e) => setPreviewDate(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
          </div>
          <button
            type="button"
            onClick={() => void previewSlots()}
            className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white"
          >
            Check Open Slots
          </button>
        </div>

        {slots.length > 0 && (
          <div className="mt-4 flex flex-wrap gap-2">
            {slots.map((s, idx) => (
              <div key={idx} className="flex items-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs">
                <span className="font-mono font-semibold">{s.time.slice(0, 5)}</span>
                <StatusBadge status={s.is_available ? "AVAILABLE" : "OCCUPIED"} />
              </div>
            ))}
          </div>
        )}
      </div>

      <DataTable title="Configured Consultation Templates" columns={columns} data={schedules} loading={loading} />

      <Modal open={modalOpen} title="Add Weekly Doctor Schedule" onClose={() => setModalOpen(false)}>
        <form onSubmit={(e) => void createSchedule(e)} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Physician</label>
            <select
              required
              value={form.doctor}
              onChange={(e) => setForm({ ...form, doctor: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">Choose physician...</option>
              {doctors.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.full_name || d.specialization}
                </option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Day of Week</label>
              <select
                value={form.day_of_week}
                onChange={(e) => setForm({ ...form, day_of_week: Number(e.target.value) })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {DAYS.map((name, idx) => (
                  <option key={name} value={idx}>
                    {name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Room</label>
              <input
                value={form.room_number}
                onChange={(e) => setForm({ ...form, room_number: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div className="flex justify-end">
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Save Schedule
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

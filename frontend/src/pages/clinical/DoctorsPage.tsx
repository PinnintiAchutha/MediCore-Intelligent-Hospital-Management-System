import React, { useEffect, useState } from "react";
import { CalendarPlus, Plus, Stethoscope } from "lucide-react";
import { api } from "../../api/client";
import { DataTable, type Column } from "../../components/DataTable";
import { Drawer } from "../../components/Drawer";
import { Modal } from "../../components/Modal";
import { PageHeader } from "../../components/PageHeader";
import { SearchFilterBar } from "../../components/SearchFilterBar";
import { StatusBadge } from "../../components/StatusBadge";

interface Doctor {
  id: string;
  user: string;
  doctor_name?: string;
  department: string;
  department_name?: string;
  license_number: string;
  specialization: string;
  qualification: string;
  consultation_fee: string;
  experience_years: number;
  availability_status: string;
  max_daily_appointments?: number;
  bio?: string;
}

export const DoctorsPage: React.FC = () => {
  const [items, setItems] = useState<Doctor[]>([]);
  const [schedules, setSchedules] = useState<Array<Record<string, unknown>>>([]);
  const [departments, setDepartments] = useState<Array<{ id: string; name: string }>>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [schedModalOpen, setSchedModalOpen] = useState(false);
  const [portalDrawerOpen, setPortalDrawerOpen] = useState(false);
  const [portalData, setPortalData] = useState<Record<string, unknown> | null>(null);
  const [schedForm, setSchedForm] = useState({
    doctor: "",
    day_of_week: 0,
    start_time: "09:00",
    end_time: "13:00",
    slot_duration_minutes: 20,
    room_number: "OPD-101",
  });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const params: Record<string, string> = {};
      if (search) params.search = search;
      if (statusFilter) params.availability_status = statusFilter;
      const [d, s, dept] = await Promise.all([
        api.get("/doctors/doctors/", { params }),
        api.get("/doctors/schedules/"),
        api.get("/hospitals/departments/?page_size=50"),
      ]);
      setItems(d.data.results ?? []);
      setSchedules(s.data.results ?? []);
      setDepartments(dept.data.results ?? []);
    } catch {
      setError("Failed to load doctor directory and schedules.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [search, statusFilter]);

  const addSchedule = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/doctors/schedules/", {
        ...schedForm,
        start_time: `${schedForm.start_time}:00`,
        end_time: `${schedForm.end_time}:00`,
      });
      setSchedModalOpen(false);
      loadData();
    } catch {
      setError("Could not add schedule.");
    }
  };

  const openDoctorPortal = async (doctorId: string) => {
    try {
      const res = await api.get("/doctors/doctors/portal_summary/", {
        params: { doctor_id: doctorId },
      });
      setPortalData(res.data);
      setPortalDrawerOpen(true);
    } catch {
      setError("Could not load doctor portal summary.");
    }
  };

  const updateAvailability = async (doctorId: string, availability_status: string) => {
    try {
      await api.patch(`/doctors/doctors/${doctorId}/`, { availability_status });
      loadData();
    } catch {
      setError("Unable to update availability status.");
    }
  };

  const cols: Column<Doctor>[] = [
    {
      key: "doctor_name",
      header: "Doctor",
      render: (r) => (
        <div>
          <div className="font-semibold text-slate-900">{r.doctor_name || r.id}</div>
          <div className="text-xs text-slate-500">{r.qualification}</div>
        </div>
      ),
    },
    { key: "specialization", header: "Specialization" },
    { key: "department_name", header: "Department" },
    { key: "license_number", header: "License" },
    { key: "experience_years", header: "Exp (yrs)" },
    { key: "consultation_fee", header: "Fee ($)" },
    {
      key: "availability_status",
      header: "Availability",
      render: (r) => <StatusBadge status={r.availability_status} />,
    },
    {
      key: "actions",
      header: "Actions",
      render: (r) => (
        <div className="flex flex-wrap gap-1.5">
          <button
            type="button"
            onClick={() => openDoctorPortal(r.id)}
            className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <Stethoscope className="h-3.5 w-3.5" /> Portal
          </button>
          <select
            aria-label="Update availability"
            value={r.availability_status}
            onChange={(e) => updateAvailability(r.id, e.target.value)}
            className="rounded border border-slate-300 px-2 py-1 text-xs"
          >
            <option value="AVAILABLE">Available</option>
            <option value="IN_SURGERY">In Surgery</option>
            <option value="ON_LEAVE">On Leave</option>
            <option value="OFF_DUTY">Off Duty</option>
          </select>
        </div>
      ),
    },
  ];

  const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Doctors & Clinical Faculty"
        subtitle={`Managing ${items.length} physicians across ${departments.length} departments`}
        actions={
          <button
            type="button"
            onClick={() => setSchedModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-medicore-700"
          >
            <CalendarPlus className="h-4 w-4" /> Add Duty Schedule
          </button>
        }
      />

      <SearchFilterBar
        search={search}
        onSearchChange={setSearch}
        searchPlaceholder="Search by doctor name, specialization, license..."
        filters={[
          {
            key: "status",
            label: "Availability",
            value: statusFilter,
            onChange: setStatusFilter,
            options: [
              { label: "Available", value: "AVAILABLE" },
              { label: "In Surgery", value: "IN_SURGERY" },
              { label: "On Leave", value: "ON_LEAVE" },
              { label: "Off Duty", value: "OFF_DUTY" },
            ],
          },
        ]}
        onReset={() => {
          setSearch("");
          setStatusFilter("");
        }}
      />

      <DataTable title="Clinical Directory" columns={cols} data={items} loading={loading} error={error} />

      <DataTable
        title="Weekly Doctor Duty Schedules"
        columns={[
          { key: "doctor_name", header: "Doctor" },
          {
            key: "day_of_week",
            header: "Day",
            render: (r) => DAYS[Number(r.day_of_week)] || String(r.day_of_week),
          },
          { key: "start_time", header: "Start" },
          { key: "end_time", header: "End" },
          { key: "slot_duration_minutes", header: "Slot (min)" },
          { key: "room_number", header: "Room" },
        ]}
        data={schedules}
        loading={loading}
      />

      <Modal open={schedModalOpen} title="Add Doctor Weekly Schedule" onClose={() => setSchedModalOpen(false)}>
        <form onSubmit={addSchedule} className="space-y-4">
          <select
            required
            value={schedForm.doctor}
            onChange={(e) => setSchedForm({ ...schedForm, doctor: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Doctor...</option>
            {items.map((d) => (
              <option key={d.id} value={d.id}>
                {d.doctor_name || d.id} ({d.specialization})
              </option>
            ))}
          </select>
          <div className="grid grid-cols-2 gap-3">
            <select
              value={schedForm.day_of_week}
              onChange={(e) => setSchedForm({ ...schedForm, day_of_week: Number(e.target.value) })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {DAYS.map((day, idx) => (
                <option key={day} value={idx}>
                  {day}
                </option>
              ))}
            </select>
            <input
              required
              placeholder="Room # (e.g. OPD-101)"
              value={schedForm.room_number}
              onChange={(e) => setSchedForm({ ...schedForm, room_number: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="grid grid-cols-3 gap-3">
            <input
              type="time"
              required
              value={schedForm.start_time}
              onChange={(e) => setSchedForm({ ...schedForm, start_time: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="time"
              required
              value={schedForm.end_time}
              onChange={(e) => setSchedForm({ ...schedForm, end_time: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="number"
              min={5}
              max={120}
              value={schedForm.slot_duration_minutes}
              onChange={(e) => setSchedForm({ ...schedForm, slot_duration_minutes: Number(e.target.value) })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setSchedModalOpen(false)} className="rounded-lg border border-slate-300 px-4 py-2 text-sm">
              Cancel
            </button>
            <button type="submit" className="inline-flex items-center gap-1 rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              <Plus className="h-4 w-4" /> Save Schedule
            </button>
          </div>
        </form>
      </Modal>

      <Drawer
        open={portalDrawerOpen}
        title="Doctor Portal Snapshot"
        subtitle="Real-time appointments, OPD, IPD, and surgery workload"
        onClose={() => setPortalDrawerOpen(false)}
      >
        <pre className="overflow-auto rounded-xl bg-slate-900 p-4 text-xs text-slate-100">
          {JSON.stringify(portalData, null, 2)}
        </pre>
      </Drawer>
    </div>
  );
};

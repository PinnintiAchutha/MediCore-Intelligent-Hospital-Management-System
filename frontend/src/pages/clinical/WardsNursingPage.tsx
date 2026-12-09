import React, { useEffect, useState } from "react";
import { BedDouble, Plus } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { PageHeader } from "../../components/PageHeader";
import { StatusBadge } from "../../components/StatusBadge";
import { Tabs } from "../../components/Tabs";

export const WardsNursingPage: React.FC = () => {
  const [tab, setTab] = useState<"beds" | "wards" | "mar" | "careplans" | "handovers">("beds");
  const [beds, setBeds] = useState<Array<Record<string, unknown>>>([]);
  const [wards, setWards] = useState<Array<Record<string, unknown>>>([]);
  const [mar, setMar] = useState<Array<Record<string, unknown>>>([]);
  const [carePlans, setCarePlans] = useState<Array<Record<string, unknown>>>([]);
  const [handovers, setHandovers] = useState<Array<Record<string, unknown>>>([]);
  const [patients, setPatients] = useState<Array<{ id: string; mrn: string; first_name: string; last_name: string }>>([]);
  const [loading, setLoading] = useState(true);
  const [allocBedId, setAllocBedId] = useState<string | null>(null);
  const [allocPatient, setAllocPatient] = useState("");
  const [marModal, setMarModal] = useState(false);
  const [marForm, setMarForm] = useState({ patient: "", medicine_name: "", dose: "", route: "IV", scheduled_time: new Date().toISOString().slice(0, 16) });
  const [careModal, setCareModal] = useState(false);
  const [careForm, setCareForm] = useState({ patient: "", care_diagnosis: "", goals: "", interventions: "" });

  const loadData = async () => {
    setLoading(true);
    try {
      const [b, w, m, c, h, p] = await Promise.all([
        api.get("/wards/beds/"),
        api.get("/wards/wards/"),
        api.get("/nursing/medications/"),
        api.get("/nursing/care-plans/"),
        api.get("/nursing/handovers/"),
        api.get("/patients/patients/?page_size=50"),
      ]);
      setBeds(b.data.results ?? []);
      setWards(w.data.results ?? []);
      setMar(m.data.results ?? []);
      setCarePlans(c.data.results ?? []);
      setHandovers(h.data.results ?? []);
      setPatients(p.data.results ?? []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const bedAction = async (id: string, action: string) => {
    await api.post(`/wards/beds/${id}/${action}/`);
    loadData();
  };

  const allocateBed = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!allocBedId) return;
    await api.post(`/wards/beds/${allocBedId}/allocate/`, { patient: allocPatient });
    setAllocBedId(null);
    setAllocPatient("");
    loadData();
  };

  const marAction = async (id: string, action: string) => {
    await api.post(`/nursing/medications/${id}/${action}/`);
    loadData();
  };

  const createMar = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/nursing/medications/", {
      ...marForm,
      scheduled_time: new Date(marForm.scheduled_time).toISOString(),
    });
    setMarModal(false);
    loadData();
  };

  const createCarePlan = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/nursing/care-plans/", careForm);
    setCareModal(false);
    loadData();
  };

  const acknowledgeHandover = async (id: string) => {
    await api.post(`/nursing/handovers/${id}/acknowledge/`);
    loadData();
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Wards, Bed Allocation & Nursing Station"
        subtitle="Real-time bed turnover, Medication Administration Record (MAR), Care Plans & Handovers"
        actions={
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setMarModal(true)}
              className="inline-flex items-center gap-1 rounded-lg bg-teal-600 px-3 py-2 text-xs font-semibold text-white"
            >
              <Plus className="h-4 w-4" /> Schedule MAR Dose
            </button>
            <button
              type="button"
              onClick={() => setCareModal(true)}
              className="inline-flex items-center gap-1 rounded-lg bg-medicore-600 px-3 py-2 text-xs font-semibold text-white"
            >
              <Plus className="h-4 w-4" /> Add Care Plan
            </button>
          </div>
        }
      />

      <Tabs
        activeKey={tab}
        onChange={(k) => setTab(k as "beds" | "wards" | "mar" | "careplans" | "handovers")}
        tabs={[
          { key: "beds", label: "Bed Allocation", badge: beds.length },
          { key: "wards", label: "Wards", badge: wards.length },
          { key: "mar", label: "MAR Doses", badge: mar.length },
          { key: "careplans", label: "Care Plans", badge: carePlans.length },
          { key: "handovers", label: "Shift Handovers", badge: handovers.length },
        ]}
      />

      {tab === "beds" && (
        <DataTable
          title="Hospital Beds & Real-Time Availability"
          loading={loading}
          data={beds}
          columns={[
            { key: "ward_name", header: "Ward" },
            { key: "bed_number", header: "Bed #" },
            { key: "bed_type", header: "Type" },
            { key: "daily_rate", header: "Daily Rate ($)" },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
            {
              key: "actions",
              header: "Bed Operations",
              render: (r) => (
                <div className="flex gap-1.5">
                  {r.status === "AVAILABLE" && (
                    <button
                      type="button"
                      onClick={() => setAllocBedId(String(r.id))}
                      className="inline-flex items-center gap-1 rounded bg-medicore-600 px-2.5 py-1 text-xs font-semibold text-white"
                    >
                      <BedDouble className="h-3.5 w-3.5" /> Allocate
                    </button>
                  )}
                  {r.status === "OCCUPIED" && (
                    <button
                      type="button"
                      onClick={() => bedAction(String(r.id), "release")}
                      className="rounded bg-amber-600 px-2.5 py-1 text-xs font-semibold text-white"
                    >
                      Release Bed
                    </button>
                  )}
                  {r.status === "CLEANING" && (
                    <button
                      type="button"
                      onClick={() => bedAction(String(r.id), "mark_clean")}
                      className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white"
                    >
                      Mark Clean
                    </button>
                  )}
                </div>
              ),
            },
          ]}
        />
      )}

      {tab === "wards" && (
        <DataTable
          title="Hospital Wards"
          loading={loading}
          data={wards}
          columns={[
            { key: "code", header: "Code" },
            { key: "name", header: "Ward Name" },
            { key: "ward_type", header: "Type" },
            { key: "floor", header: "Floor" },
            { key: "total_beds", header: "Capacity" },
          ]}
        />
      )}

      {tab === "mar" && (
        <DataTable
          title="Nursing Medication Administration Record (MAR)"
          loading={loading}
          data={mar}
          columns={[
            { key: "patient_name", header: "Patient" },
            { key: "medicine_name", header: "Medicine" },
            { key: "dose", header: "Dose" },
            { key: "route", header: "Route" },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
            {
              key: "actions",
              header: "Actions",
              render: (r) =>
                r.status === "SCHEDULED" ? (
                  <div className="flex gap-1.5">
                    <button
                      type="button"
                      onClick={() => marAction(String(r.id), "administer")}
                      className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white"
                    >
                      Administer
                    </button>
                    <button
                      type="button"
                      onClick={() => marAction(String(r.id), "hold")}
                      className="rounded border border-slate-300 px-2.5 py-1 text-xs"
                    >
                      Hold
                    </button>
                  </div>
                ) : null,
            },
          ]}
        />
      )}

      {tab === "careplans" && (
        <DataTable
          title="Nursing Care Plans"
          loading={loading}
          data={carePlans}
          columns={[
            { key: "patient_name", header: "Patient" },
            { key: "care_diagnosis", header: "Care Diagnosis" },
            { key: "goals", header: "Goals" },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
          ]}
        />
      )}

      {tab === "handovers" && (
        <DataTable
          title="Nursing Shift Handovers"
          loading={loading}
          data={handovers}
          columns={[
            { key: "ward_name", header: "Ward" },
            { key: "shift_date", header: "Date" },
            { key: "shift_type", header: "Shift" },
            { key: "critical_alerts", header: "Critical Alerts" },
            {
              key: "acknowledged_at",
              header: "Acknowledge",
              render: (r) =>
                r.acknowledged_at ? (
                  <StatusBadge status="VERIFIED" />
                ) : (
                  <button
                    type="button"
                    onClick={() => acknowledgeHandover(String(r.id))}
                    className="rounded bg-medicore-600 px-2.5 py-1 text-xs font-semibold text-white"
                  >
                    Acknowledge
                  </button>
                ),
            },
          ]}
        />
      )}

      <Modal open={Boolean(allocBedId)} title="Allocate Bed to Patient" onClose={() => setAllocBedId(null)}>
        <form onSubmit={allocateBed} className="space-y-4">
          <select
            required
            value={allocPatient}
            onChange={(e) => setAllocPatient(e.target.value)}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Patient...</option>
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.mrn} — {p.first_name} {p.last_name}
              </option>
            ))}
          </select>
          <div className="flex justify-end">
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Confirm Allocation
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={marModal} title="Schedule MAR Medication Dose" onClose={() => setMarModal(false)}>
        <form onSubmit={createMar} className="space-y-4">
          <select
            required
            value={marForm.patient}
            onChange={(e) => setMarForm({ ...marForm, patient: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Patient...</option>
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.mrn} — {p.first_name} {p.last_name}
              </option>
            ))}
          </select>
          <input
            required
            placeholder="Medicine Name"
            value={marForm.medicine_name}
            onChange={(e) => setMarForm({ ...marForm, medicine_name: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="grid grid-cols-2 gap-3">
            <input
              required
              placeholder="Dose (e.g. 500mg)"
              value={marForm.dose}
              onChange={(e) => setMarForm({ ...marForm, dose: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <select
              value={marForm.route}
              onChange={(e) => setMarForm({ ...marForm, route: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="IV">IV</option>
              <option value="ORAL">Oral</option>
              <option value="IM">IM</option>
              <option value="SC">SC</option>
            </select>
          </div>
          <div className="flex justify-end">
            <button type="submit" className="rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white">
              Schedule Dose
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={careModal} title="Add Nursing Care Plan" onClose={() => setCareModal(false)}>
        <form onSubmit={createCarePlan} className="space-y-4">
          <select
            required
            value={careForm.patient}
            onChange={(e) => setCareForm({ ...careForm, patient: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Patient...</option>
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.mrn} — {p.first_name} {p.last_name}
              </option>
            ))}
          </select>
          <input
            required
            placeholder="Nursing Care Diagnosis"
            value={careForm.care_diagnosis}
            onChange={(e) => setCareForm({ ...careForm, care_diagnosis: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            required
            placeholder="Goals"
            value={careForm.goals}
            onChange={(e) => setCareForm({ ...careForm, goals: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <textarea
            required
            placeholder="Interventions"
            value={careForm.interventions}
            onChange={(e) => setCareForm({ ...careForm, interventions: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex justify-end">
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Save Care Plan
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

import React, { useEffect, useState } from "react";
import { BedDouble, CheckCircle2, RefreshCw } from "lucide-react";
import { api } from "../../api/client";
import { Modal } from "../../components/Modal";
import { PageHeader } from "../../components/PageHeader";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";

interface BedRecord {
  id: string;
  ward: string;
  ward_name: string;
  bed_number: string;
  bed_type: string;
  status: string;
  daily_rate: string;
}

interface WardSummary {
  ward_id: string;
  ward_name: string;
  total_beds: number;
  occupied_beds: number;
  available_beds: number;
  occupancy_rate_pct: number;
}

const BED_COLORS: Record<string, string> = {
  AVAILABLE: "border-emerald-300 bg-emerald-50 hover:bg-emerald-100 text-emerald-900",
  OCCUPIED: "border-amber-300 bg-amber-50 hover:bg-amber-100 text-amber-900",
  CLEANING: "border-sky-300 bg-sky-50 hover:bg-sky-100 text-sky-900",
  RESERVED: "border-indigo-300 bg-indigo-50 hover:bg-indigo-100 text-indigo-900",
  MAINTENANCE: "border-rose-300 bg-rose-50 hover:bg-rose-100 text-rose-900",
};

export const BedBoardPage: React.FC = () => {
  const [beds, setBeds] = useState<BedRecord[]>([]);
  const [summary, setSummary] = useState<{
    total_beds: number;
    occupied_beds: number;
    available_beds: number;
    occupancy_rate_pct: number;
    by_ward: WardSummary[];
  } | null>(null);
  const [patients, setPatients] = useState<Array<{ id: string; mrn: string; first_name: string; last_name: string }>>([]);
  const [selectedBed, setSelectedBed] = useState<BedRecord | null>(null);
  const [patientId, setPatientId] = useState("");
  const [loading, setLoading] = useState(true);

  const loadBoard = async () => {
    setLoading(true);
    try {
      const [b, s, p] = await Promise.all([
        api.get("/wards/beds/?page_size=100"),
        api.get("/wards/beds/occupancy_summary/"),
        api.get("/patients/patients/?page_size=50"),
      ]);
      setBeds(b.data.results ?? []);
      setSummary(s.data);
      setPatients(p.data.results ?? []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadBoard();
  }, []);

  const handleAllocate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedBed || !patientId) return;
    await api.post(`/wards/beds/${selectedBed.id}/allocate/`, { patient: patientId });
    setSelectedBed(null);
    setPatientId("");
    loadBoard();
  };

  const handleTransition = async (bed: BedRecord, action: "release" | "mark_clean") => {
    await api.post(`/wards/beds/${bed.id}/${action}/`, {});
    setSelectedBed(null);
    loadBoard();
  };

  const grouped = beds.reduce<Record<string, BedRecord[]>>((acc, bed) => {
    const key = bed.ward_name || "General";
    if (!acc[key]) acc[key] = [];
    acc[key].push(bed);
    return acc;
  }, {});

  return (
    <div className="space-y-6">
      <PageHeader
        title="Visual Bed Management & Ward Capacity Board"
        subtitle="Click any bed tile to allocate an admitted patient, release, or mark sanitized"
        actions={
          <button
            type="button"
            onClick={loadBoard}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Refresh Board
          </button>
        }
      />

      {summary && (
        <div className="grid gap-4 sm:grid-cols-4">
          <StatCard title="Total Licensed Beds" value={summary.total_beds} accent="blue" icon={<BedDouble className="h-5 w-5" />} />
          <StatCard title="Occupied Beds" value={summary.occupied_beds} accent="amber" />
          <StatCard title="Available Beds" value={summary.available_beds} accent="emerald" icon={<CheckCircle2 className="h-5 w-5" />} />
          <StatCard title="Occupancy Rate" value={`${summary.occupancy_rate_pct}%`} accent="teal" />
        </div>
      )}

      {loading ? (
        <div className="h-48 animate-pulse rounded-xl bg-slate-200" />
      ) : (
        <div className="space-y-6">
          {Object.entries(grouped).map(([wardName, wardBeds]) => (
            <div key={wardName} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="mb-4 flex items-center justify-between">
                <h3 className="text-base font-semibold text-slate-900">{wardName}</h3>
                <span className="text-xs text-slate-500">
                  {wardBeds.filter((b) => b.status === "AVAILABLE").length} / {wardBeds.length} available
                </span>
              </div>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6">
                {wardBeds.map((bed) => (
                  <button
                    key={bed.id}
                    type="button"
                    onClick={() => setSelectedBed(bed)}
                    className={`rounded-xl border p-3 text-left transition ${
                      BED_COLORS[bed.status] || "border-slate-200 bg-slate-50"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-bold">{bed.bed_number}</span>
                      <BedDouble className="h-4 w-4 opacity-70" />
                    </div>
                    <div className="mt-1 text-[11px] font-medium opacity-80">{bed.bed_type}</div>
                    <div className="mt-2">
                      <StatusBadge status={bed.status} />
                    </div>
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal
        open={Boolean(selectedBed)}
        title={`Bed ${selectedBed?.bed_number || ""} (${selectedBed?.ward_name || ""})`}
        onClose={() => setSelectedBed(null)}
      >
        {selectedBed && (
          <div className="space-y-4">
            <div className="flex items-center justify-between rounded-lg bg-slate-50 p-3 text-xs">
              <span>Current Status:</span>
              <StatusBadge status={selectedBed.status} />
            </div>
            {selectedBed.status === "AVAILABLE" && (
              <form onSubmit={handleAllocate} className="space-y-3">
                <select
                  required
                  value={patientId}
                  onChange={(e) => setPatientId(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="">Select Patient to Allocate...</option>
                  {patients.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.mrn} — {p.first_name} {p.last_name}
                    </option>
                  ))}
                </select>
                <button
                  type="submit"
                  className="w-full rounded-lg bg-medicore-600 py-2 text-xs font-semibold text-white"
                >
                  Allocate Bed
                </button>
              </form>
            )}
            {selectedBed.status === "OCCUPIED" && (
              <button
                type="button"
                onClick={() => handleTransition(selectedBed, "release")}
                className="w-full rounded-lg bg-amber-600 py-2 text-xs font-semibold text-white"
              >
                Release Bed (Move to Cleaning)
              </button>
            )}
            {selectedBed.status === "CLEANING" && (
              <button
                type="button"
                onClick={() => handleTransition(selectedBed, "mark_clean")}
                className="w-full rounded-lg bg-emerald-600 py-2 text-xs font-semibold text-white"
              >
                Mark Bed Sanitized & Available
              </button>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};

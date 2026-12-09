import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { BedDouble, HeartPulse, Pill, Sparkles } from "lucide-react";
import { api } from "../../../api/client";
import { ChartCard } from "../../../components/ChartCard";
import { DataTable, type Column } from "../../../components/DataTable";
import { StatCard } from "../../../components/StatCard";
import { StatusBadge } from "../../../components/StatusBadge";
import { extractResults, type RoleDashboardProps } from "./dashboardUtils";

interface OccupancySummary {
  total_beds?: number;
  available_beds?: number;
  occupied_beds?: number;
  reserved_beds?: number;
  cleaning_beds?: number;
  maintenance_beds?: number;
  occupancy_rate?: number;
  by_ward?: Array<{
    ward_id: string;
    ward_name: string;
    ward_code: string;
    available: number;
    occupied: number;
    cleaning: number;
    occupancy_rate: number;
  }>;
}

interface MarRow {
  id: string;
  patient_name: string;
  medicine_name: string;
  dose: string;
  route: string;
  scheduled_time?: string;
  status: string;
}

interface EmergencyVisitRow {
  id: string;
  er_number: string;
  patient_display_name?: string;
  patient_name?: string;
  temporary_name?: string;
  arrival_mode: string;
  chief_complaint: string;
  status: string;
  triage_assessments?: Array<{ esi_level: number; pain_score?: number }>;
}

export const NurseDashboard: React.FC<RoleDashboardProps> = ({ onRefresh }) => {
  const [occupancy, setOccupancy] = useState<OccupancySummary>({});
  const [medications, setMedications] = useState<MarRow[]>([]);
  const [erVisits, setErVisits] = useState<EmergencyVisitRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadStationData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [occRes, marRes, erRes] = await Promise.all([
        api.get("/wards/beds/occupancy_summary/").catch(() => ({ data: {} })),
        api.get("/nursing/medications/").catch(() => ({ data: { results: [] } })),
        api.get("/emergency/visits/").catch(() => ({ data: { results: [] } })),
      ]);
      setOccupancy((occRes.data as OccupancySummary) || {});
      setMedications(extractResults<MarRow>(marRes.data));
      setErVisits(extractResults<EmergencyVisitRow>(erRes.data));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadStationData();
  }, [loadStationData]);

  const handleMarAction = async (id: string, action: "administer" | "hold") => {
    setBusyId(id);
    setError(null);
    try {
      await api.post(`/nursing/medications/${id}/${action}/`, {
        notes: action === "hold" ? "Held by nursing station review" : "Administered on schedule",
      });
      await loadStationData();
      onRefresh();
    } catch {
      setError(`Could not ${action} medication dose.`);
    } finally {
      setBusyId(null);
    }
  };

  const dueMeds = medications.filter((m) => m.status === "SCHEDULED");
  const activeEr = erVisits.filter((v) => !["DISCHARGED", "TRANSFERRED"].includes((v.status || "").toUpperCase()));
  const byWard = Array.isArray(occupancy.by_ward) ? occupancy.by_ward : [];

  const marColumns: Column<MarRow>[] = [
    {
      key: "patient_name",
      header: "Patient",
      render: (r) => <span className="font-semibold text-slate-900">{r.patient_name || "Patient"}</span>,
    },
    { key: "medicine_name", header: "Medication" },
    { key: "dose", header: "Dose" },
    { key: "route", header: "Route" },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions",
      header: "MAR Action",
      render: (r) =>
        r.status === "SCHEDULED" ? (
          <div className="flex gap-1.5">
            <button
              type="button"
              disabled={busyId === r.id}
              onClick={() => handleMarAction(r.id, "administer")}
              className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
            >
              Administer
            </button>
            <button
              type="button"
              disabled={busyId === r.id}
              onClick={() => handleMarAction(r.id, "hold")}
              className="rounded border border-slate-300 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              Hold
            </button>
          </div>
        ) : null,
    },
  ];

  const erColumns: Column<EmergencyVisitRow>[] = [
    { key: "er_number", header: "ER #" },
    {
      key: "patient",
      header: "Patient",
      render: (r) => (
        <span className="font-semibold text-slate-900">
          {r.patient_display_name || r.patient_name || r.temporary_name || "Unidentified"}
        </span>
      ),
    },
    { key: "arrival_mode", header: "Arrival" },
    { key: "chief_complaint", header: "Chief Complaint" },
    {
      key: "esi",
      header: "ESI Triage",
      render: (r) => {
        const esi = r.triage_assessments?.[0]?.esi_level;
        if (!esi) return <StatusBadge status="PENDING" />;
        return <StatusBadge status={esi <= 2 ? "CRITICAL" : "ACTIVE"} />;
      },
    },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
  ];

  return (
    <div className="space-y-6">
      {/* Bed Status Summary KPIs */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Bed Occupancy"
          value={`${occupancy.occupancy_rate ?? 0}%`}
          subtitle={`${occupancy.occupied_beds ?? 0} occupied of ${occupancy.total_beds ?? 0}`}
          accent="blue"
          icon={<BedDouble className="h-5 w-5" />}
        />
        <StatCard
          title="Available & Cleaning"
          value={occupancy.available_beds ?? 0}
          subtitle={`${occupancy.cleaning_beds ?? 0} cleaning • ${occupancy.maintenance_beds ?? 0} maint`}
          accent="teal"
          icon={<Sparkles className="h-5 w-5" />}
        />
        <StatCard
          title="Due MAR Doses"
          value={dueMeds.length}
          subtitle={`${medications.length} total MAR entries`}
          accent="amber"
          icon={<Pill className="h-5 w-5" />}
        />
        <StatCard
          title="Active ER Triage Queue"
          value={activeEr.length}
          subtitle="Patients requiring triage / care"
          accent="rose"
          icon={<HeartPulse className="h-5 w-5" />}
        />
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-700">
          {error}
        </div>
      )}

      {/* Ward Bed Chart & Quick Navigation */}
      <div className="grid gap-6 lg:grid-cols-2">
        <ChartCard
          title="Ward Bed Status Overview"
          subtitle="Live occupied, available, and turnover beds per ward"
          rightSlot={
            <Link to="/wards-nursing" className="text-xs font-semibold text-medicore-600 hover:underline">
              Manage Beds
            </Link>
          }
        >
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={byWard}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="ward_name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="occupied" name="Occupied" stackId="b" fill="#d97706" />
              <Bar dataKey="available" name="Available" stackId="b" fill="#059669" />
              <Bar dataKey="cleaning" name="Cleaning" stackId="b" fill="#64748b" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-base font-semibold text-slate-900">Ward Readiness Summary</h3>
              <p className="text-xs text-slate-500">Capacity and open beds across nursing units</p>
            </div>
            <Link to="/emr" className="text-xs font-semibold text-medicore-600 hover:underline">
              Record Vitals
            </Link>
          </div>
          {byWard.length === 0 ? (
            <p className="py-12 text-center text-sm text-slate-500">No ward capacity data available.</p>
          ) : (
            <div className="space-y-3">
              {byWard.map((w) => (
                <div key={w.ward_id} className="rounded-lg border border-slate-100 bg-slate-50 p-3">
                  <div className="flex items-center justify-between text-xs font-semibold text-slate-800">
                    <span>
                      {w.ward_name} ({w.ward_code})
                    </span>
                    <span>
                      {w.available} available / {w.occupied} occupied ({w.occupancy_rate}%)
                    </span>
                  </div>
                  <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-200">
                    <div
                      className={`h-full ${w.occupancy_rate >= 85 ? "bg-rose-500" : "bg-teal-600"}`}
                      style={{ width: `${Math.min(100, w.occupancy_rate)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Due MAR Medications Table */}
      <DataTable
        title="Due Medication Administration Record (MAR)"
        loading={loading}
        data={dueMeds.length > 0 ? dueMeds : medications.slice(0, 8)}
        columns={marColumns}
        emptyMessage="No scheduled medication doses pending."
        actions={
          <Link to="/wards-nursing" className="text-xs font-semibold text-medicore-600 hover:underline">
            Full MAR Log
          </Link>
        }
      />

      {/* ER Triage Queue Table */}
      <DataTable
        title="Emergency Department Triage Queue"
        loading={loading}
        data={activeEr.length > 0 ? activeEr : erVisits.slice(0, 8)}
        columns={erColumns}
        emptyMessage="No active emergency department patients."
        actions={
          <Link to="/emergency" className="text-xs font-semibold text-rose-600 hover:underline">
            Open ER Intake
          </Link>
        }
      />
    </div>
  );
};

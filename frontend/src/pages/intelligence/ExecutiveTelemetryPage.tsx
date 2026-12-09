import React, { useEffect, useState } from "react";
import { Activity, BedDouble, DollarSign, FlaskConical } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../../api/client";
import { StatCard } from "../../components/StatCard";
import { ChartCard } from "../../components/ChartCard";
import { DataTable, Column } from "../../components/DataTable";

interface DeptUtilRow {
  department_id: string;
  department_code: string;
  department_name: string;
  appointments: number;
  admissions: number;
  total_encounters: number;
}

interface ExecutivePayload {
  lookback_days: number;
  bed_metrics: {
    total_beds: number;
    occupied_beds: number;
    occupancy_pct: number;
    discharged_count: number;
    bed_turnover_ratio: number;
    avg_length_of_stay_days: number;
  };
  outpatient_metrics: {
    total_appointments: number;
    completed_appointments: number;
    noshow_count: number;
    noshow_rate_pct: number;
  };
  emergency_metrics: {
    total_er_visits: number;
    esi_1_2_critical_cases: number;
  };
  diagnostics_metrics: {
    total_lab_orders: number;
    verified_lab_orders: number;
    stat_lab_orders: number;
    lab_completion_pct: number;
  };
  revenue_cycle_metrics: {
    billed_amount: string;
    collected_amount: string;
    collection_efficiency_pct: number;
  };
  department_utilization: DeptUtilRow[];
}

export const ExecutiveTelemetryPage: React.FC = () => {
  const [days, setDays] = useState(30);
  const [data, setData] = useState<ExecutivePayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadTelemetry = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await api.get(`/analytics/executive-summary/?days=${days}`);
        setData(res.data);
      } catch {
        setError("Unable to load executive telemetry summary.");
      } finally {
        setLoading(false);
      }
    };
    void loadTelemetry();
  }, [days]);

  const columns: Column<DeptUtilRow>[] = [
    { key: "department_code", header: "Code", render: (r) => <span className="font-mono font-semibold">{r.department_code}</span> },
    { key: "department_name", header: "Department" },
    { key: "appointments", header: "OPD Appointments" },
    { key: "admissions", header: "IPD Admissions" },
    { key: "total_encounters", header: "Total Encounters", render: (r) => <span className="font-bold">{r.total_encounters}</span> },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Executive Hospital Telemetry</h1>
          <p className="text-sm text-slate-500">
            Hospital-wide throughput, ALOS, bed turnover, lab verification SLA, and revenue collection efficiency
          </p>
        </div>
        <select
          aria-label="Lookback Window"
          value={days}
          onChange={(e) => setDays(Number(e.target.value))}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700"
        >
          <option value={7}>Last 7 Days</option>
          <option value={30}>Last 30 Days</option>
          <option value={90}>Last 90 Days</option>
        </select>
      </div>

      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div>}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Bed Occupancy / ALOS"
          value={data ? `${data.bed_metrics.occupancy_pct}%` : "—"}
          subtitle={data ? `ALOS ${data.bed_metrics.avg_length_of_stay_days}d | Turnover ${data.bed_metrics.bed_turnover_ratio}` : ""}
          accent="blue"
          icon={<BedDouble className="h-5 w-5" />}
        />
        <StatCard
          title="No-Show Rate"
          value={data ? `${data.outpatient_metrics.noshow_rate_pct}%` : "—"}
          subtitle={data ? `${data.outpatient_metrics.total_appointments} scheduled appts` : ""}
          accent="amber"
          icon={<Activity className="h-5 w-5" />}
        />
        <StatCard
          title="Lab Verification SLA"
          value={data ? `${data.diagnostics_metrics.lab_completion_pct}%` : "—"}
          subtitle={data ? `${data.diagnostics_metrics.stat_lab_orders} STAT requests` : ""}
          accent="teal"
          icon={<FlaskConical className="h-5 w-5" />}
        />
        <StatCard
          title="Collection Efficiency"
          value={data ? `${data.revenue_cycle_metrics.collection_efficiency_pct}%` : "—"}
          subtitle={data ? `Collected $${data.revenue_cycle_metrics.collected_amount}` : ""}
          accent="emerald"
          icon={<DollarSign className="h-5 w-5" />}
        />
      </div>

      <ChartCard title="Department Encounter Workload">
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data?.department_utilization ?? []}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="department_code" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="appointments" name="OPD Appointments" fill="#2563eb" radius={[4, 4, 0, 0]} />
              <Bar dataKey="admissions" name="IPD Admissions" fill="#0d9488" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>

      <DataTable
        title="Department Throughput Matrix"
        columns={columns}
        data={(data?.department_utilization ?? []).map((d) => ({ ...d, id: d.department_id }))}
        loading={loading}
      />
    </div>
  );
};

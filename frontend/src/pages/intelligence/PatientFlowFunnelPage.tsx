import React, { useEffect, useState } from "react";
import { Activity, ArrowRightLeft } from "lucide-react";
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

interface FlowPayload {
  lookback_days: number;
  stages: Array<{ stage: string; count: number }>;
  conversion_rates: {
    appointment_completion_pct: number;
    er_to_ipd_conversion_pct: number;
    ipd_discharge_finalization_pct: number;
    surgery_completion_pct: number;
  };
  er_intake_by_time_block: Array<{ window: string; visits: number }>;
}

export const PatientFlowFunnelPage: React.FC = () => {
  const [days, setDays] = useState(30);
  const [data, setData] = useState<FlowPayload | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchFlow = async () => {
      setError(null);
      try {
        const res = await api.get(`/analytics/patient-flow/?days=${days}`);
        setData(res.data);
      } catch {
        setError("Unable to load hospital patient flow metrics.");
      }
    };
    void fetchFlow();
  }, [days]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Hospital Patient Flow & Conversion Funnel</h1>
          <p className="text-sm text-slate-500">
            Longitudinal throughput across outpatient booking, emergency arrival, inpatient stay, surgery, and discharge
          </p>
        </div>
        <select
          aria-label="Window days"
          value={days}
          onChange={(e) => setDays(Number(e.target.value))}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold"
        >
          <option value={7}>Last 7 Days</option>
          <option value={30}>Last 30 Days</option>
          <option value={90}>Last 90 Days</option>
        </select>
      </div>

      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div>}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Appointment Completion"
          value={data ? `${data.conversion_rates.appointment_completion_pct}%` : "—"}
          accent="blue"
          icon={<Activity className="h-5 w-5" />}
        />
        <StatCard
          title="ER → IPD Conversion"
          value={data ? `${data.conversion_rates.er_to_ipd_conversion_pct}%` : "—"}
          accent="amber"
          icon={<ArrowRightLeft className="h-5 w-5" />}
        />
        <StatCard
          title="Discharge Finalization"
          value={data ? `${data.conversion_rates.ipd_discharge_finalization_pct}%` : "—"}
          accent="teal"
        />
        <StatCard
          title="OT Surgery Completion"
          value={data ? `${data.conversion_rates.surgery_completion_pct}%` : "—"}
          accent="emerald"
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <ChartCard title="Clinical Care Journey Stage Volumes">
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.stages ?? []}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="stage" tick={{ fontSize: 10 }} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="count" name="Encounters" fill="#2563eb" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Emergency Arrivals by Time-of-Day Block">
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.er_intake_by_time_block ?? []}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="window" tick={{ fontSize: 10 }} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="visits" name="ER Arrivals" fill="#0d9488" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>
    </div>
  );
};

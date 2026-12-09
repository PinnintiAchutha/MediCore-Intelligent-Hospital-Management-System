import React, { useEffect, useState } from "react";
import { AlertCircle, Clock, DollarSign, RefreshCw } from "lucide-react";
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
import { StatusBadge } from "../../components/StatusBadge";

interface ActionQueueRow {
  id?: string;
  invoice_id: string;
  invoice_number: string;
  patient_name: string;
  due_date: string;
  days_past_due: number;
  balance_due: string;
  dunning_stage: string;
}

interface AgingPayload {
  as_of_date: string;
  total_outstanding: string;
  overdue_invoices_count: number;
  buckets: Record<string, { count: number; amount: string }>;
  action_queue: ActionQueueRow[];
}

export const ReceivablesAgingPage: React.FC = () => {
  const [data, setData] = useState<AgingPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAging = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get("/billing/invoices/aging-report/");
      setData(res.data);
    } catch {
      setError("Failed to load accounts receivable aging analytics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadAging();
  }, []);

  const chartData = data
    ? Object.entries(data.buckets).map(([bucket, val]) => ({
        bucket: bucket.replace("days_", "").replace("_plus", "+").replace("_", "–"),
        amount: Number(val.amount),
        count: val.count,
      }))
    : [];

  const columns: Column<ActionQueueRow>[] = [
    { key: "invoice_number", header: "Invoice #", render: (r) => <span className="font-mono font-semibold">{r.invoice_number}</span> },
    { key: "patient_name", header: "Patient" },
    { key: "due_date", header: "Due Date" },
    { key: "days_past_due", header: "Days Overdue" },
    { key: "balance_due", header: "Balance", render: (r) => <span className="font-semibold">${r.balance_due}</span> },
    { key: "dunning_stage", header: "Dunning Stage", render: (r) => <StatusBadge status={r.dunning_stage} /> },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Receivables Aging & Dunning Queue</h1>
          <p className="text-sm text-slate-500">
            Track unpaid patient invoices across 30/60/90+ day aging buckets and follow-up stages
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadAging()}
          className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3.5 py-2 text-xs font-semibold text-white"
        >
          <RefreshCw className="h-4 w-4" /> Refresh Aging
        </button>
      </div>

      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div>}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          title="Total Outstanding"
          value={data ? `$${data.total_outstanding}` : "—"}
          accent="amber"
          icon={<DollarSign className="h-5 w-5" />}
        />
        <StatCard
          title="Overdue Invoices"
          value={data?.overdue_invoices_count ?? 0}
          accent="rose"
          icon={<AlertCircle className="h-5 w-5" />}
        />
        <StatCard
          title="90+ Day Balance"
          value={data ? `$${data.buckets.days_90_plus?.amount ?? "0.00"}` : "—"}
          accent="blue"
          icon={<Clock className="h-5 w-5" />}
        />
      </div>

      <ChartCard title="Receivables Exposure by Aging Bucket">
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="bucket" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="amount" name="Balance ($)" fill="#f59e0b" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>

      <DataTable
        title="Overdue Follow-Up Action Queue"
        columns={columns}
        data={(data?.action_queue ?? []).map((r) => ({ ...r, id: r.invoice_id }))}
        loading={loading}
        emptyMessage="No overdue receivables requiring follow-up."
      />
    </div>
  );
};

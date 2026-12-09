import React, { useEffect, useState } from "react";
import { CheckCircle2, RefreshCw, ShieldAlert } from "lucide-react";
import { api } from "../../api/client";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";

interface IntegrityPayload {
  checked_at: string;
  status: string;
  total_critical_anomalies: number;
  expired_stock_batches_warning: number;
  checks: Record<string, number>;
}

export const DataIntegrityPage: React.FC = () => {
  const [report, setReport] = useState<IntegrityPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const runScan = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get("/analytics/integrity-check/");
      setReport(res.data);
    } catch {
      setError("Failed to execute live database invariant verification.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void runScan();
  }, []);

  const entries = report ? Object.entries(report.checks) : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Database Integrity & Invariant Verifier</h1>
          <p className="text-sm text-slate-500">
            Cross-module audit verifying bed allocations, pharmacy stock batches, inventory ledgers, and invoice balances
          </p>
        </div>
        <button
          type="button"
          onClick={() => void runScan()}
          className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3.5 py-2 text-xs font-semibold text-white"
        >
          <RefreshCw className="h-4 w-4" /> Re-Run Audit
        </button>
      </div>

      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div>}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          title="Overall Integrity"
          value={report?.status ?? (loading ? "SCANNING" : "—")}
          accent={report?.status === "HEALTHY" ? "emerald" : "rose"}
          icon={report?.status === "HEALTHY" ? <CheckCircle2 className="h-5 w-5" /> : <ShieldAlert className="h-5 w-5" />}
        />
        <StatCard
          title="Critical Anomalies"
          value={report?.total_critical_anomalies ?? 0}
          accent={(report?.total_critical_anomalies ?? 0) === 0 ? "emerald" : "rose"}
        />
        <StatCard
          title="Expired Batch Warnings"
          value={report?.expired_stock_batches_warning ?? 0}
          accent={(report?.expired_stock_batches_warning ?? 0) === 0 ? "teal" : "amber"}
        />
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-4 text-base font-semibold text-slate-900">Cross-Module Invariant Checks</h2>
        <div className="divide-y divide-slate-100">
          {entries.map(([key, count]) => (
            <div key={key} className="flex items-center justify-between py-3 text-sm">
              <span className="font-mono text-xs text-slate-700">{key}</span>
              <div className="flex items-center gap-3">
                <span className="font-semibold text-slate-900">{count}</span>
                <StatusBadge status={count === 0 ? "HEALTHY" : "CRITICAL"} />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

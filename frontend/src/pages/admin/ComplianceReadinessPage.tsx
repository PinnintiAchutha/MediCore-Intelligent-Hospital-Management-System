import React, { useEffect, useState } from "react";
import { RefreshCw, ShieldCheck } from "lucide-react";
import { api } from "../../api/client";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";

interface ComplianceControl {
  control_id: string;
  name: string;
  status: string;
  details: string;
}

interface CompliancePayload {
  generated_at: string;
  readiness_score_pct: number;
  controls_passed: number;
  controls_total: number;
  controls: ComplianceControl[];
  disclaimer: string;
}

export const ComplianceReadinessPage: React.FC = () => {
  const [data, setData] = useState<CompliancePayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadCompliance = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get("/analytics/compliance-readiness/");
      setData(res.data);
    } catch {
      setError("Failed to evaluate platform technical readiness safeguards.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadCompliance();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Privacy & Technical Readiness Audit</h1>
          <p className="text-sm text-slate-500">
            Automated evaluation of encryption-at-rest, MFA adoption, audit retention, and alert triage posture
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadCompliance()}
          className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3.5 py-2 text-xs font-semibold text-white"
        >
          <RefreshCw className="h-4 w-4" /> Refresh Posture
        </button>
      </div>

      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div>}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          title="Readiness Score"
          value={data ? `${data.readiness_score_pct}%` : loading ? "..." : "—"}
          accent={(data?.readiness_score_pct ?? 0) >= 80 ? "emerald" : "amber"}
          icon={<ShieldCheck className="h-5 w-5" />}
        />
        <StatCard
          title="Controls Passing"
          value={data ? `${data.controls_passed} / ${data.controls_total}` : "—"}
          accent="blue"
        />
        <StatCard
          title="Verification Mode"
          value="LOCAL TELEMETRY"
          subtitle="Internal safeguards check only"
          accent="teal"
        />
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-4 text-base font-semibold text-slate-900">Technical Safeguard Controls</h2>
        <div className="divide-y divide-slate-100">
          {(data?.controls ?? []).map((ctrl) => (
            <div key={ctrl.control_id} className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="text-sm font-semibold text-slate-900">
                  <span className="mr-2 font-mono text-xs text-slate-500">{ctrl.control_id}</span>
                  {ctrl.name}
                </p>
                <p className="text-xs text-slate-600">{ctrl.details}</p>
              </div>
              <StatusBadge status={ctrl.status} />
            </div>
          ))}
        </div>
        {data?.disclaimer && (
          <p className="mt-4 rounded-lg bg-slate-50 p-3 text-xs text-slate-500">{data.disclaimer}</p>
        )}
      </div>
    </div>
  );
};

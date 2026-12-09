import React, { useEffect, useState } from "react";
import { Download, FileSpreadsheet, Plus, Shield } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { PageHeader } from "../../components/PageHeader";
import { StatCard } from "../../components/StatCard";

export const AnalyticsReportsPage: React.FC = () => {
  const [reports, setReports] = useState<Array<Record<string, unknown>>>([]);
  const [aiRuns, setAiRuns] = useState<Array<Record<string, unknown>>>([]);
  const [posture, setPosture] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    setLoading(true);
    try {
      const [rep, ai, pos] = await Promise.all([
        api.get("/analytics/reports/"),
        api.get("/analytics/ai-runs/"),
        api.get("/audit/security-alerts/posture/").catch(() => ({ data: null })),
      ]);
      setReports(rep.data.results ?? []);
      setAiRuns(ai.data.results ?? []);
      setPosture(pos.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const createSnapshot = async () => {
    const dash = await api.get("/analytics/dashboard/");
    await api.post("/analytics/reports/", {
      report_type: "EXECUTIVE_KPI",
      title: `Executive Snapshot ${new Date().toISOString().slice(0, 10)}`,
      parameters_json: { scope: dash.data.scope },
      summary_json: { kpi_cards: dash.data.kpi_cards },
    });
    loadData();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Executive Reporting, CSV Exports & AI Audit History"
        subtitle="Generate persistent report snapshots, download live CSV ledgers, and inspect AI forecast logs"
        actions={
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={createSnapshot}
              className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3.5 py-2 text-xs font-semibold text-white"
            >
              <Plus className="h-4 w-4" /> Capture Report Snapshot
            </button>
            <a
              href="/api/v1/analytics/export-csv/?report_type=clinical"
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700"
            >
              <Download className="h-3.5 w-3.5" /> Clinical CSV
            </a>
            <a
              href="/api/v1/analytics/export-csv/?report_type=financial"
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700"
            >
              <FileSpreadsheet className="h-3.5 w-3.5" /> Financial CSV
            </a>
            <a
              href="/api/v1/analytics/export-csv/?report_type=inventory"
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700"
            >
              <Download className="h-3.5 w-3.5" /> Inventory CSV
            </a>
          </div>
        }
      />

      {posture && (
        <div className="grid gap-4 sm:grid-cols-3">
          <StatCard
            title="Security Posture Score"
            value={`${String(posture.score)}/100 (Grade ${String(posture.grade)})`}
            accent="emerald"
            icon={<Shield className="h-5 w-5" />}
          />
          <StatCard title="MFA Adoption" value={`${String(posture.mfa_adoption_pct)}%`} accent="blue" />
          <StatCard title="Total Audit Events" value={String(posture.total_audit_events)} accent="teal" />
        </div>
      )}

      <DataTable
        title="Saved Report Snapshots"
        loading={loading}
        data={reports}
        columns={[
          { key: "report_type", header: "Report Type" },
          { key: "title", header: "Title" },
          { key: "generated_at", header: "Generated At" },
        ]}
      />

      <DataTable
        title="AI Forecast & Inference Audit History"
        loading={loading}
        data={aiRuns}
        columns={[
          { key: "model_name", header: "Model" },
          { key: "created_at", header: "Executed At" },
        ]}
      />
    </div>
  );
};

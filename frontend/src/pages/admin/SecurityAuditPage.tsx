import React, { useEffect, useState } from "react";
import { AlertOctagon, Lock, ShieldCheck } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { PageHeader } from "../../components/PageHeader";
import { SearchFilterBar } from "../../components/SearchFilterBar";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";

export const SecurityAuditPage: React.FC = () => {
  const [alerts, setAlerts] = useState<Array<Record<string, unknown>>>([]);
  const [logs, setLogs] = useState<Array<Record<string, unknown>>>([]);
  const [summary, setSummary] = useState<Record<string, number>>({});
  const [severityFilter, setSeverityFilter] = useState("");
  const [logSearch, setLogSearch] = useState("");
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    setLoading(true);
    try {
      const alertParams: Record<string, string> = {};
      if (severityFilter) alertParams.severity = severityFilter;
      const logParams: Record<string, string | number> = { page_size: 25 };
      if (logSearch) logParams.search = logSearch;

      const [a, l, s] = await Promise.all([
        api.get("/audit/security-alerts/", { params: alertParams }),
        api.get("/audit/logs/", { params: logParams }),
        api.get("/audit/security-alerts/summary/"),
      ]);
      setAlerts(a.data.results ?? []);
      setLogs(l.data.results ?? []);
      setSummary(s.data ?? {});
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [severityFilter, logSearch]);

  const resolveAlert = async (id: string) => {
    await api.post(`/audit/security-alerts/${id}/resolve/`);
    loadData();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Security Monitoring & Immutable Audit Trail"
        subtitle="Real-time threat alerts, brute-force detections, and mutating API audit logs"
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          title="Total Security Alerts"
          value={summary.total_alerts ?? 0}
          accent="amber"
          icon={<AlertOctagon className="h-5 w-5" />}
        />
        <StatCard
          title="Unresolved Alerts"
          value={summary.unresolved_alerts ?? 0}
          accent="rose"
          icon={<ShieldCheck className="h-5 w-5" />}
        />
        <StatCard
          title="Failed Login Events"
          value={summary.recent_failed_logins ?? 0}
          accent="blue"
          icon={<Lock className="h-5 w-5" />}
        />
      </div>

      <SearchFilterBar
        search={logSearch}
        onSearchChange={setLogSearch}
        searchPlaceholder="Filter audit logs by action, actor, or endpoint..."
        filters={[
          {
            key: "severity",
            label: "Severity",
            value: severityFilter,
            onChange: setSeverityFilter,
            options: [
              { label: "Critical", value: "CRITICAL" },
              { label: "High", value: "HIGH" },
              { label: "Medium", value: "MEDIUM" },
              { label: "Low", value: "LOW" },
            ],
          },
        ]}
        onReset={() => {
          setLogSearch("");
          setSeverityFilter("");
        }}
      />

      <DataTable
        title="Security Monitoring & Threat Alerts"
        loading={loading}
        data={alerts}
        columns={[
          { key: "alert_type", header: "Alert Type" },
          { key: "severity", header: "Severity", render: (r) => <StatusBadge status={String(r.severity)} /> },
          { key: "description", header: "Description" },
          { key: "source_ip", header: "Source IP" },
          {
            key: "is_resolved",
            header: "Status",
            render: (r) =>
              r.is_resolved ? (
                <StatusBadge status="COMPLETED" />
              ) : (
                <button
                  type="button"
                  onClick={() => resolveAlert(String(r.id))}
                  className="rounded bg-medicore-600 px-2.5 py-1 text-xs font-semibold text-white"
                >
                  Resolve
                </button>
              ),
          },
        ]}
      />

      <DataTable
        title="Immutable-Intent API & Clinical Audit Trail"
        loading={loading}
        data={logs}
        columns={[
          { key: "action", header: "Action" },
          { key: "actor_email", header: "Actor" },
          { key: "method", header: "Method" },
          { key: "path", header: "Endpoint" },
          { key: "status_code", header: "Status" },
        ]}
      />
    </div>
  );
};

import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Building2, CheckCircle2, Globe2, ShieldAlert, Users } from "lucide-react";
import { api } from "../../../api/client";
import { ChartCard } from "../../../components/ChartCard";
import { DataTable, type Column } from "../../../components/DataTable";
import { StatCard } from "../../../components/StatCard";
import { StatusBadge } from "../../../components/StatusBadge";
import type { DashboardResponse } from "../../../types";
import { extractResults, formatCurrency } from "./dashboardUtils";

interface HospitalRow {
  id: string;
  code: string;
  name: string;
  hospital_type: string;
  city: string;
  bed_capacity: number;
  accreditation: string;
}

interface SecurityAlertRow {
  id: string;
  alert_type: string;
  severity: string;
  description: string;
  source_ip: string;
  is_resolved: boolean;
  created_at?: string;
}

interface SuperAdminDashboardProps {
  dashboardData: DashboardResponse;
  selectedHospitalId: string;
  onHospitalChange: (hospitalId: string) => void;
  onRefresh: () => void;
}

export const SuperAdminDashboard: React.FC<SuperAdminDashboardProps> = ({
  dashboardData,
  selectedHospitalId,
  onHospitalChange,
  onRefresh,
}) => {
  const [hospitals, setHospitals] = useState<HospitalRow[]>([]);
  const [alerts, setAlerts] = useState<SecurityAlertRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionError, setActionError] = useState<string | null>(null);
  const [resolvingId, setResolvingId] = useState<string | null>(null);

  const loadNetworkData = useCallback(async () => {
    setLoading(true);
    setActionError(null);
    try {
      const [hospRes, alertRes] = await Promise.all([
        api.get("/hospitals/hospitals/").catch(() => ({ data: { results: [] } })),
        api
          .get("/audit/security-alerts/", {
            params: selectedHospitalId ? { hospital: selectedHospitalId } : undefined,
          })
          .catch(() => ({ data: { results: [] } })),
      ]);
      setHospitals(extractResults<HospitalRow>(hospRes.data));
      setAlerts(extractResults<SecurityAlertRow>(alertRes.data));
    } finally {
      setLoading(false);
    }
  }, [selectedHospitalId]);

  useEffect(() => {
    loadNetworkData();
  }, [loadNetworkData]);

  const handleResolveAlert = async (alertId: string) => {
    setResolvingId(alertId);
    setActionError(null);
    try {
      await api.post(`/audit/security-alerts/${alertId}/resolve/`, {});
      await loadNetworkData();
      onRefresh();
    } catch {
      setActionError("Unable to resolve security alert.");
    } finally {
      setResolvingId(null);
    }
  };

  const ops = dashboardData.summary?.operations || {};
  const sec = dashboardData.summary?.security || {};
  const hr = dashboardData.summary?.hr || {};
  const fin = dashboardData.summary?.financial || {};

  const admissionsChartData = (dashboardData.admissions_trend || []).map((row) => ({
    label: (row as Record<string, unknown>).label || row.date,
    ipd: (row as Record<string, unknown>).ipd_admissions ?? row.admissions ?? 0,
    opd: (row as Record<string, unknown>).opd_visits ?? 0,
    er: (row as Record<string, unknown>).er_visits ?? 0,
    discharges: row.discharges ?? 0,
  }));

  const revenueChartData = (dashboardData.revenue_vs_collections || []).map((row) => ({
    period: (row as Record<string, unknown>).period || row.month || row.label || "",
    billed: Number(row.billed ?? 0),
    collected: Number(row.collected ?? 0),
  }));

  const hospitalColumns: Column<HospitalRow>[] = [
    { key: "code", header: "Code" },
    {
      key: "name",
      header: "Facility",
      render: (r) => <span className="font-semibold text-slate-900">{r.name}</span>,
    },
    { key: "hospital_type", header: "Type" },
    { key: "city", header: "City" },
    { key: "bed_capacity", header: "Beds" },
    {
      key: "accreditation",
      header: "Accreditation",
      render: (r) => <StatusBadge status={r.accreditation || "ACTIVE"} />,
    },
    {
      key: "scope",
      header: "Scope",
      render: (r) => (
        <button
          type="button"
          onClick={() => onHospitalChange(selectedHospitalId === r.id ? "" : r.id)}
          className={`rounded px-2.5 py-1 text-xs font-semibold ${
            selectedHospitalId === r.id
              ? "bg-medicore-600 text-white"
              : "border border-slate-300 text-slate-700 hover:bg-slate-50"
          }`}
        >
          {selectedHospitalId === r.id ? "Viewing Facility" : "Filter View"}
        </button>
      ),
    },
  ];

  const openAlerts = alerts.filter((a) => !a.is_resolved);

  return (
    <div className="space-y-6">
      {/* Multi-Hospital Switcher */}
      <div className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm lg:flex-row lg:items-center">
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
            <Globe2 className="h-4 w-4 text-medicore-600" />
            <span>Hospital Network Scope:</span>
          </div>
          <select
            aria-label="Multi-hospital switcher"
            value={selectedHospitalId}
            onChange={(e) => onHospitalChange(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 focus:border-medicore-500 focus:outline-none"
          >
            <option value="">All Network Hospitals ({hospitals.length})</option>
            {hospitals.map((h) => (
              <option key={h.id} value={h.id}>
                {h.name} ({h.code})
              </option>
            ))}
          </select>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Link
            to="/admin/hospitals"
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Manage Hospitals & Config
          </Link>
          <Link
            to="/admin/security"
            className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
          >
            Audit & Security Center
          </Link>
        </div>
      </div>

      {/* Network Summary Strip */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Network Hospitals"
          value={Number(ops.hospitals_total ?? hospitals.length)}
          subtitle={`${Number(ops.departments_total ?? 0)} active departments`}
          accent="blue"
          icon={<Building2 className="h-5 w-5" />}
        />
        <StatCard
          title="Workforce Headcount"
          value={Number(hr.staff_total ?? 0)}
          subtitle={`${Number(hr.attendance_present_today ?? 0)} present today`}
          accent="teal"
          icon={<Users className="h-5 w-5" />}
        />
        <StatCard
          title="Unresolved Alerts"
          value={Number(sec.unresolved_security_alerts ?? openAlerts.length)}
          subtitle={`${Number(sec.critical_security_alerts ?? 0)} critical severity`}
          accent="rose"
          icon={<ShieldAlert className="h-5 w-5" />}
        />
        <StatCard
          title="Total Billed Volume"
          value={formatCurrency(fin.total_billed)}
          subtitle={`Collected: ${formatCurrency(fin.total_collected)}`}
          accent="emerald"
          icon={<CheckCircle2 className="h-5 w-5" />}
        />
      </div>

      {actionError && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-700">
          {actionError}
        </div>
      )}

      {/* Admissions & Revenue Charts */}
      <div className="grid gap-6 lg:grid-cols-2">
        <ChartCard
          title="Network Clinical Volume (14 Days)"
          subtitle="IPD admissions, OPD visits, ER intake, and discharges"
        >
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={admissionsChartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="label" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="opd" name="OPD Visits" stroke="#1d6fe8" strokeWidth={2} />
              <Line type="monotone" dataKey="ipd" name="IPD Admissions" stroke="#0d9488" strokeWidth={2} />
              <Line type="monotone" dataKey="er" name="ER Visits" stroke="#e11d48" strokeWidth={2} />
              <Line type="monotone" dataKey="discharges" name="Discharges" stroke="#64748b" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard
          title="Network Revenue vs Collections (6 Months)"
          subtitle="Monthly invoiced totals vs completed payments"
        >
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={revenueChartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="period" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="billed" name="Billed ($)" fill="#1d6fe8" radius={[4, 4, 0, 0]} />
              <Bar dataKey="collected" name="Collected ($)" fill="#059669" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Hospitals List & Security Alerts Feed */}
      <div className="grid gap-6 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <DataTable
            title="Active Network Hospitals"
            loading={loading}
            data={hospitals}
            columns={hospitalColumns}
            emptyMessage="No hospitals found in network."
          />
        </div>

        <div className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
            <div>
              <h3 className="text-base font-semibold text-slate-900">Security Alerts Feed</h3>
              <p className="text-xs text-slate-500">{openAlerts.length} open alerts requiring review</p>
            </div>
            <Link to="/admin/security" className="text-xs font-semibold text-medicore-600 hover:underline">
              View All
            </Link>
          </div>
          <div className="max-h-96 divide-y divide-slate-100 overflow-y-auto">
            {loading ? (
              <div className="space-y-3 p-4">
                {[1, 2, 3].map((n) => (
                  <div key={n} className="h-14 animate-pulse rounded bg-slate-100" />
                ))}
              </div>
            ) : alerts.length === 0 ? (
              <div className="px-5 py-10 text-center text-sm text-slate-500">
                No security alerts recorded.
              </div>
            ) : (
              alerts.slice(0, 8).map((alert) => (
                <div key={alert.id} className="space-y-1.5 p-4">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-slate-900">{alert.alert_type}</span>
                    <StatusBadge status={alert.severity || "HIGH"} />
                  </div>
                  <p className="text-xs text-slate-600">{alert.description}</p>
                  <div className="flex items-center justify-between pt-1 text-[11px] text-slate-500">
                    <span>IP: {alert.source_ip || "N/A"}</span>
                    {alert.is_resolved ? (
                      <StatusBadge status="COMPLETED" />
                    ) : (
                      <button
                        type="button"
                        disabled={resolvingId === alert.id}
                        onClick={() => handleResolveAlert(alert.id)}
                        className="rounded bg-medicore-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-medicore-700 disabled:opacity-50"
                      >
                        {resolvingId === alert.id ? "Resolving..." : "Resolve"}
                      </button>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

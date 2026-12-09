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
import { Activity, BedDouble, Download, PackageCheck, Stethoscope } from "lucide-react";
import { api } from "../../../api/client";
import { ChartCard } from "../../../components/ChartCard";
import { DataTable, type Column } from "../../../components/DataTable";
import { StatCard } from "../../../components/StatCard";
import { StatusBadge } from "../../../components/StatusBadge";
import { downloadCsvReport, extractResults, type RoleDashboardProps } from "./dashboardUtils";

interface WardOccupancyRow {
  ward_id: string;
  ward_code: string;
  ward_name: string;
  ward_type: string;
  registered_beds: number;
  available: number;
  occupied: number;
  reserved: number;
  cleaning: number;
  maintenance: number;
  occupancy_rate: number;
}

export const HospitalAdminDashboard: React.FC<RoleDashboardProps> = ({ dashboardData }) => {
  const [wardRows, setWardRows] = useState<WardOccupancyRow[]>([]);
  const [departmentsCount, setDepartmentsCount] = useState<number>(0);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState<string | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);

  const loadFacilityData = useCallback(async () => {
    setLoading(true);
    try {
      const [occRes, deptRes] = await Promise.all([
        api.get("/wards/beds/occupancy_summary/").catch(() => ({ data: {} })),
        api.get("/hospitals/departments/").catch(() => ({ data: { results: [] } })),
      ]);
      const byWard = Array.isArray(occRes.data?.by_ward) ? (occRes.data.by_ward as WardOccupancyRow[]) : [];
      setWardRows(byWard);
      const depts = extractResults(deptRes.data);
      setDepartmentsCount(Number(deptRes.data?.count ?? depts.length ?? 0));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadFacilityData();
  }, [loadFacilityData]);

  const handleExport = async (type: "clinical" | "financial" | "inventory") => {
    setExporting(type);
    setExportError(null);
    try {
      await downloadCsvReport(type);
    } catch {
      setExportError(`Failed to export ${type} CSV report.`);
    } finally {
      setExporting(null);
    }
  };

  const ops = dashboardData.summary?.operations || {};
  const clin = dashboardData.summary?.clinical || {};
  const diag = dashboardData.summary?.diagnostics_pharmacy || {};

  const deptChartData = (dashboardData.department_workload || []).map((d) => ({
    department: d.department,
    appointments: Number((d as Record<string, unknown>).appointments ?? 0),
    opd_visits: Number((d as Record<string, unknown>).opd_visits ?? d.visits ?? 0),
    ipd_admissions: Number((d as Record<string, unknown>).ipd_admissions ?? d.active_admissions ?? 0),
  }));

  const bedChartData = (dashboardData.bed_occupancy_by_ward || []).map((w) => ({
    ward: w.ward,
    occupied: Number((w as Record<string, unknown>).occupied_beds ?? w.occupied ?? 0),
    available: Number((w as Record<string, unknown>).available_beds ?? w.available ?? 0),
    maintenance: Number((w as Record<string, unknown>).maintenance_beds ?? 0),
  }));

  const wardColumns: Column<WardOccupancyRow>[] = [
    { key: "ward_code", header: "Code" },
    {
      key: "ward_name",
      header: "Ward",
      render: (r) => <span className="font-semibold text-slate-900">{r.ward_name}</span>,
    },
    { key: "ward_type", header: "Type", render: (r) => <StatusBadge status={r.ward_type} /> },
    { key: "registered_beds", header: "Total" },
    { key: "occupied", header: "Occupied" },
    { key: "available", header: "Available" },
    {
      key: "cleaning_maint",
      header: "Cleaning / Maint",
      render: (r) => r.cleaning + r.maintenance,
    },
    {
      key: "occupancy_rate",
      header: "Occupancy",
      render: (r) => (
        <div className="flex items-center gap-2">
          <div className="h-2 w-20 overflow-hidden rounded-full bg-slate-200">
            <div
              className={`h-full ${
                r.occupancy_rate >= 85 ? "bg-rose-500" : r.occupancy_rate >= 65 ? "bg-amber-500" : "bg-emerald-500"
              }`}
              style={{ width: `${Math.min(100, r.occupancy_rate)}%` }}
            />
          </div>
          <span className="text-xs font-semibold text-slate-700">{r.occupancy_rate}%</span>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* CSV Exports & Operational Links */}
      <div className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm lg:flex-row lg:items-center">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Facility CSV Exports:
          </span>
          {(["clinical", "financial", "inventory"] as const).map((reportType) => (
            <button
              key={reportType}
              type="button"
              disabled={exporting === reportType}
              onClick={() => handleExport(reportType)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold capitalize text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              <Download className="h-3.5 w-3.5 text-medicore-600" />
              {exporting === reportType ? `Exporting ${reportType}...` : `${reportType} CSV`}
            </button>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Link
            to="/wards-nursing"
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Wards & Beds
          </Link>
          <Link
            to="/hr"
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Staff & Shifts
          </Link>
          <Link
            to="/ai-intelligence"
            className="rounded-lg bg-medicore-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-medicore-700"
          >
            AI Forecasts
          </Link>
        </div>
      </div>

      {exportError && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-700">
          {exportError}
        </div>
      )}

      {/* Facility KPIs */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Departments & Wards"
          value={`${Number(ops.departments_total ?? departmentsCount)} / ${Number(ops.wards_total ?? wardRows.length)}`}
          subtitle="Active clinical units"
          accent="blue"
          icon={<Activity className="h-5 w-5" />}
        />
        <StatCard
          title="Available Beds"
          value={Number(ops.beds_available ?? 0)}
          subtitle={`${Number(ops.beds_occupied ?? 0)} occupied of ${Number(ops.beds_total ?? 0)}`}
          accent="teal"
          icon={<BedDouble className="h-5 w-5" />}
        />
        <StatCard
          title="Doctors Available"
          value={Number(clin.doctors_available ?? 0)}
          subtitle={`${Number(clin.doctors_total ?? 0)} total faculty • ${Number(clin.surgeries_scheduled ?? 0)} surgeries`}
          accent="emerald"
          icon={<Stethoscope className="h-5 w-5" />}
        />
        <StatCard
          title="Supply & Pharmacy Alerts"
          value={Number(diag.medicines_low_stock ?? 0) + Number(ops.inventory_low_stock ?? 0)}
          subtitle={`${Number(ops.open_purchase_orders ?? 0)} open purchase orders`}
          accent="amber"
          icon={<PackageCheck className="h-5 w-5" />}
        />
      </div>

      {/* Department Workload & Ward Occupancy Charts */}
      <div className="grid gap-6 lg:grid-cols-2">
        <ChartCard
          title="Department Workload"
          subtitle="Scheduled appointments, OPD visits, and IPD admissions"
        >
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={deptChartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="department" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="appointments" name="Appointments" fill="#1d6fe8" radius={[4, 4, 0, 0]} />
              <Bar dataKey="opd_visits" name="OPD Visits" fill="#0d9488" radius={[4, 4, 0, 0]} />
              <Bar dataKey="ipd_admissions" name="IPD Admissions" fill="#d97706" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Ward Bed Occupancy" subtitle="Occupied, available, and maintenance beds by ward">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={bedChartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="ward" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="occupied" name="Occupied" stackId="a" fill="#d97706" />
              <Bar dataKey="available" name="Available" stackId="a" fill="#059669" />
              <Bar dataKey="maintenance" name="Cleaning/Maint" stackId="a" fill="#64748b" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Ward Bed Occupancy Detail Table */}
      <DataTable
        title="Ward-by-Ward Bed Capacity & Turnover"
        loading={loading}
        data={wardRows.map((w) => ({ ...w, id: w.ward_id }))}
        columns={wardColumns}
        emptyMessage="No ward occupancy records available."
      />
    </div>
  );
};

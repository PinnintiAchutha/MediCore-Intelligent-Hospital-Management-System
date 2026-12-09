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
import { AlertTriangle, CalendarClock, Download, Pill } from "lucide-react";
import { api } from "../../../api/client";
import { ChartCard } from "../../../components/ChartCard";
import { DataTable, type Column } from "../../../components/DataTable";
import { StatCard } from "../../../components/StatCard";
import { StatusBadge } from "../../../components/StatusBadge";
import { downloadCsvReport, extractResults, type RoleDashboardProps } from "./dashboardUtils";

interface PrescriptionRow {
  id: string;
  prescription_number: string;
  patient_name?: string;
  doctor_name?: string;
  status: string;
  prescribed_at?: string;
  items?: Array<{ id: string; medicine_name?: string }>;
}

interface MedicineRow {
  id: string;
  sku: string;
  name: string;
  generic_name?: string;
  dosage_form?: string;
  current_stock: number;
  reorder_level: number;
  nearest_expiry_date?: string | null;
}

interface BatchRow {
  id: string;
  medicine_name?: string;
  medicine_sku?: string;
  batch_number: string;
  expiry_date: string;
  quantity_remaining: number;
  is_expired?: boolean;
}

export const PharmacistDashboard: React.FC<RoleDashboardProps> = ({ onRefresh }) => {
  const [prescriptions, setPrescriptions] = useState<PrescriptionRow[]>([]);
  const [lowStock, setLowStock] = useState<MedicineRow[]>([]);
  const [expiringSoon, setExpiringSoon] = useState<MedicineRow[]>([]);
  const [batches, setBatches] = useState<BatchRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadPharmacyData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [rxRes, lowRes, expRes, batchRes] = await Promise.all([
        api.get("/pharmacy/prescriptions/").catch(() => ({ data: { results: [] } })),
        api.get("/pharmacy/medicines/low_stock/").catch(() => ({ data: { results: [] } })),
        api.get("/pharmacy/medicines/expiring_soon/").catch(() => ({ data: { results: [] } })),
        api.get("/pharmacy/batches/").catch(() => ({ data: { results: [] } })),
      ]);
      setPrescriptions(extractResults<PrescriptionRow>(rxRes.data));
      setLowStock(extractResults<MedicineRow>(lowRes.data));
      setExpiringSoon(extractResults<MedicineRow>(expRes.data));
      setBatches(extractResults<BatchRow>(batchRes.data));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadPharmacyData();
  }, [loadPharmacyData]);

  const handleDispense = async (id: string) => {
    setBusyId(id);
    setError(null);
    try {
      await api.post(`/pharmacy/prescriptions/${id}/dispense/`, {
        counseling_notes: "Dispensed via Pharmacist Dashboard",
      });
      await loadPharmacyData();
      onRefresh();
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Unable to dispense prescription.");
    } finally {
      setBusyId(null);
    }
  };

  const pendingRx = prescriptions.filter((p) =>
    ["PENDING", "PARTIALLY_DISPENSED"].includes((p.status || "").toUpperCase())
  );

  const stockChartData = lowStock.slice(0, 8).map((m) => ({
    medicine: m.name.length > 14 ? `${m.name.slice(0, 14)}…` : m.name,
    current: m.current_stock,
    reorder: m.reorder_level,
  }));

  const expiringBatchRows =
    batches.length > 0
      ? batches
          .filter((b) => b.quantity_remaining > 0)
          .sort((a, b) => a.expiry_date.localeCompare(b.expiry_date))
          .slice(0, 10)
      : expiringSoon.map((m) => ({
          id: m.id,
          medicine_name: m.name,
          medicine_sku: m.sku,
          batch_number: "ACTIVE-LOT",
          expiry_date: m.nearest_expiry_date || "Within 30d",
          quantity_remaining: m.current_stock,
          is_expired: false,
        }));

  const rxColumns: Column<PrescriptionRow>[] = [
    { key: "prescription_number", header: "Rx #" },
    {
      key: "patient_name",
      header: "Patient",
      render: (r) => <span className="font-semibold text-slate-900">{r.patient_name || "Patient"}</span>,
    },
    { key: "doctor_name", header: "Prescriber" },
    {
      key: "items_count",
      header: "Items",
      render: (r) => (Array.isArray(r.items) ? r.items.length : 0),
    },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions",
      header: "Dispense",
      render: (r) =>
        r.status === "PENDING" || r.status === "PARTIALLY_DISPENSED" ? (
          <button
            type="button"
            disabled={busyId === r.id}
            onClick={() => handleDispense(r.id)}
            className="rounded bg-teal-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-teal-700 disabled:opacity-50"
          >
            {busyId === r.id ? "Dispensing..." : "Dispense Rx"}
          </button>
        ) : null,
    },
  ];

  const lowStockColumns: Column<MedicineRow>[] = [
    { key: "sku", header: "SKU" },
    {
      key: "name",
      header: "Medicine",
      render: (r) => <span className="font-semibold text-slate-900">{r.name}</span>,
    },
    { key: "dosage_form", header: "Form" },
    {
      key: "current_stock",
      header: "Stock",
      render: (r) => <span className="font-semibold text-rose-600">{r.current_stock}</span>,
    },
    { key: "reorder_level", header: "Reorder Level" },
  ];

  const expiryColumns: Column<BatchRow>[] = [
    {
      key: "medicine_name",
      header: "Medicine",
      render: (r) => <span className="font-semibold text-slate-900">{r.medicine_name || "Medicine"}</span>,
    },
    { key: "batch_number", header: "Batch #" },
    { key: "expiry_date", header: "Expiry Date" },
    { key: "quantity_remaining", header: "Remaining Qty" },
    {
      key: "status",
      header: "Alert",
      render: (r) => <StatusBadge status={r.is_expired ? "CRITICAL" : "PENDING"} />,
    },
  ];

  return (
    <div className="space-y-6">
      {/* Pharmacy Quick Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
          <Pill className="h-4 w-4 text-teal-600" />
          <span>Dispensary Queue & Formulary Watch</span>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => downloadCsvReport("inventory").catch(() => setError("Failed to export inventory CSV."))}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-3.5 w-3.5" /> Export Inventory CSV
          </button>
          <Link
            to="/pharmacy"
            className="rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-700"
          >
            Open Pharmacy Console
          </Link>
        </div>
      </div>

      {/* Pharmacy Summary Strip */}
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          title="Pending Rx Queue"
          value={pendingRx.length}
          subtitle={`${prescriptions.length} total prescriptions`}
          accent="blue"
          icon={<Pill className="h-5 w-5" />}
        />
        <StatCard
          title="Low Stock Medicines"
          value={lowStock.length}
          subtitle="At or below reorder threshold"
          accent="amber"
          icon={<AlertTriangle className="h-5 w-5" />}
        />
        <StatCard
          title="Expiring Within 30d"
          value={expiringSoon.length}
          subtitle={`${expiringBatchRows.length} tracked active lots`}
          accent="rose"
          icon={<CalendarClock className="h-5 w-5" />}
        />
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-700">
          {error}
        </div>
      )}

      {/* Pending Rx Dispense Queue + Low Stock Chart */}
      <div className="grid gap-6 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <DataTable
            title="Pending Prescriptions Dispense Queue"
            loading={loading}
            data={pendingRx.length > 0 ? pendingRx : prescriptions.slice(0, 8)}
            columns={rxColumns}
            emptyMessage="No pending prescriptions to dispense."
          />
        </div>

        <ChartCard title="Critical Stock vs Reorder Level" subtitle="Medicines needing replenishment">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={stockChartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="medicine" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="current" name="Current Stock" fill="#e11d48" radius={[4, 4, 0, 0]} />
              <Bar dataKey="reorder" name="Reorder Level" fill="#d97706" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Low Stock & Expiring Batches Tables */}
      <div className="grid gap-6 lg:grid-cols-2">
        <DataTable
          title="Low-Stock Medicines"
          loading={loading}
          data={lowStock}
          columns={lowStockColumns}
          emptyMessage="All medicines are above reorder levels."
        />
        <DataTable
          title="Expiring Medicine Batches"
          loading={loading}
          data={expiringBatchRows}
          columns={expiryColumns}
          emptyMessage="No batches expiring within 30 days."
        />
      </div>
    </div>
  );
};

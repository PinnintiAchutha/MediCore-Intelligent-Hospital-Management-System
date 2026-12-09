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
import { AlertCircle, FlaskConical, Scan } from "lucide-react";
import { api } from "../../../api/client";
import { ChartCard } from "../../../components/ChartCard";
import { DataTable, type Column } from "../../../components/DataTable";
import { StatCard } from "../../../components/StatCard";
import { StatusBadge } from "../../../components/StatusBadge";
import { extractResults, type RoleDashboardProps } from "./dashboardUtils";

interface LabOrderRow {
  id: string;
  order_number: string;
  patient_name?: string;
  test_name?: string;
  priority: string;
  sample_barcode?: string;
  status: string;
}

interface RadiologyOrderRow {
  id: string;
  order_number: string;
  patient_name?: string;
  modality: string;
  body_part: string;
  priority: string;
  status: string;
}

export const LabTechDashboard: React.FC<RoleDashboardProps> = ({ onRefresh }) => {
  const [labOrders, setLabOrders] = useState<LabOrderRow[]>([]);
  const [radOrders, setRadOrders] = useState<RadiologyOrderRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadDiagnostics = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [labRes, radRes] = await Promise.all([
        api.get("/laboratory/orders/").catch(() => ({ data: { results: [] } })),
        api.get("/radiology/orders/").catch(() => ({ data: { results: [] } })),
      ]);
      setLabOrders(extractResults<LabOrderRow>(labRes.data));
      setRadOrders(extractResults<RadiologyOrderRow>(radRes.data));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDiagnostics();
  }, [loadDiagnostics]);

  const runLabAction = async (id: string, action: "collect_sample" | "verify") => {
    setBusyId(id);
    setError(null);
    try {
      await api.post(`/laboratory/orders/${id}/${action}/`, {});
      await loadDiagnostics();
      onRefresh();
    } catch {
      setError(`Could not execute ${action.replace("_", " ")} on lab order.`);
    } finally {
      setBusyId(null);
    }
  };

  const runRadAction = async (id: string, action: "schedule" | "complete_imaging") => {
    setBusyId(id);
    setError(null);
    try {
      const body = action === "schedule" ? { scheduled_at: new Date().toISOString() } : {};
      await api.post(`/radiology/orders/${id}/${action}/`, body);
      await loadDiagnostics();
      onRefresh();
    } catch {
      setError(`Could not execute ${action.replace("_", " ")} on imaging order.`);
    } finally {
      setBusyId(null);
    }
  };

  const statLabOrders = labOrders.filter(
    (l) =>
      ["STAT", "URGENT"].includes((l.priority || "").toUpperCase()) &&
      !["VERIFIED", "CANCELLED"].includes((l.status || "").toUpperCase())
  );
  const pendingCollection = labOrders.filter((l) => l.status === "ORDERED");
  const pendingRad = radOrders.filter(
    (r) => !["REPORTED", "CANCELLED"].includes((r.status || "").toUpperCase())
  );

  const sortedLabQueue = [...labOrders]
    .filter((l) => !["VERIFIED", "CANCELLED"].includes((l.status || "").toUpperCase()))
    .sort((a, b) => {
      const rank = (p: string) => (p === "STAT" ? 0 : p === "URGENT" ? 1 : 2);
      return rank(a.priority) - rank(b.priority);
    });

  const pipelineChartData = [
    {
      stage: "Ordered",
      Lab: labOrders.filter((l) => l.status === "ORDERED").length,
      Radiology: radOrders.filter((r) => r.status === "ORDERED").length,
    },
    {
      stage: "Collected / Scheduled",
      Lab: labOrders.filter((l) => l.status === "SAMPLE_COLLECTED").length,
      Radiology: radOrders.filter((r) => r.status === "SCHEDULED").length,
    },
    {
      stage: "In Progress",
      Lab: labOrders.filter((l) => l.status === "IN_PROGRESS").length,
      Radiology: radOrders.filter((r) => r.status === "IN_PROGRESS").length,
    },
    {
      stage: "Completed",
      Lab: labOrders.filter((l) => ["COMPLETED", "VERIFIED"].includes(l.status)).length,
      Radiology: radOrders.filter((r) => ["COMPLETED", "REPORTED"].includes(r.status)).length,
    },
  ];

  const labColumns: Column<LabOrderRow>[] = [
    { key: "order_number", header: "Lab #" },
    {
      key: "patient_name",
      header: "Patient",
      render: (r) => <span className="font-semibold text-slate-900">{r.patient_name || "Patient"}</span>,
    },
    { key: "test_name", header: "Test" },
    { key: "priority", header: "Priority", render: (r) => <StatusBadge status={r.priority || "ROUTINE"} /> },
    { key: "sample_barcode", header: "Barcode" },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "action",
      header: "Bench Action",
      render: (r) => (
        <div className="flex gap-1.5">
          {r.status === "ORDERED" && (
            <button
              type="button"
              disabled={busyId === r.id}
              onClick={() => runLabAction(r.id, "collect_sample")}
              className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
            >
              Collect Sample
            </button>
          )}
          {r.status === "COMPLETED" && (
            <button
              type="button"
              disabled={busyId === r.id}
              onClick={() => runLabAction(r.id, "verify")}
              className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
            >
              Verify
            </button>
          )}
        </div>
      ),
    },
  ];

  const radColumns: Column<RadiologyOrderRow>[] = [
    { key: "order_number", header: "Order #" },
    {
      key: "patient_name",
      header: "Patient",
      render: (r) => <span className="font-semibold text-slate-900">{r.patient_name || "Patient"}</span>,
    },
    { key: "modality", header: "Modality" },
    { key: "body_part", header: "Body Part" },
    { key: "priority", header: "Priority", render: (r) => <StatusBadge status={r.priority || "ROUTINE"} /> },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "action",
      header: "Imaging Action",
      render: (r) => (
        <div className="flex gap-1.5">
          {r.status === "ORDERED" && (
            <button
              type="button"
              disabled={busyId === r.id}
              onClick={() => runRadAction(r.id, "schedule")}
              className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
            >
              Schedule
            </button>
          )}
          {r.status === "SCHEDULED" && (
            <button
              type="button"
              disabled={busyId === r.id}
              onClick={() => runRadAction(r.id, "complete_imaging")}
              className="rounded bg-indigo-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              Complete Scan
            </button>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Diagnostics Summary Cards */}
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          title="Pending Specimen Collection"
          value={pendingCollection.length}
          subtitle={`${labOrders.length} total lab orders`}
          accent="blue"
          icon={<FlaskConical className="h-5 w-5" />}
        />
        <StatCard
          title="STAT / Urgent Lab Queue"
          value={statLabOrders.length}
          subtitle="High-priority diagnostic runs"
          accent="rose"
          icon={<AlertCircle className="h-5 w-5" />}
        />
        <StatCard
          title="Radiology Modality Queue"
          value={pendingRad.length}
          subtitle={`${radOrders.length} total imaging orders`}
          accent="teal"
          icon={<Scan className="h-5 w-5" />}
        />
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-700">
          {error}
        </div>
      )}

      {/* Diagnostics Pipeline Chart */}
      <ChartCard
        title="Diagnostics Workflow Throughput"
        subtitle="Laboratory vs Radiology order stages"
        rightSlot={
          <div className="flex gap-2">
            <Link to="/laboratory" className="text-xs font-semibold text-medicore-600 hover:underline">
              Lab Console
            </Link>
            <Link to="/radiology" className="text-xs font-semibold text-teal-600 hover:underline">
              Radiology PACS
            </Link>
          </div>
        }
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={pipelineChartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="stage" tick={{ fontSize: 11 }} />
            <YAxis tick={{ fontSize: 11 }} />
            <Tooltip />
            <Legend />
            <Bar dataKey="Lab" fill="#1d6fe8" radius={[4, 4, 0, 0]} />
            <Bar dataKey="Radiology" fill="#0d9488" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      {/* Lab & Radiology Queues */}
      <DataTable
        title="Pending Specimen Collection & STAT Lab Queue"
        loading={loading}
        data={sortedLabQueue.length > 0 ? sortedLabQueue : labOrders.slice(0, 8)}
        columns={labColumns}
        emptyMessage="No pending laboratory orders."
      />

      <DataTable
        title="Radiology Modality Queue"
        loading={loading}
        data={pendingRad.length > 0 ? pendingRad : radOrders.slice(0, 8)}
        columns={radColumns}
        emptyMessage="No pending radiology orders."
      />
    </div>
  );
};

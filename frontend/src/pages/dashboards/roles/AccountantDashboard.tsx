import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CreditCard, Download, FileWarning, Landmark, Receipt } from "lucide-react";
import { api } from "../../../api/client";
import { ChartCard } from "../../../components/ChartCard";
import { DataTable, type Column } from "../../../components/DataTable";
import { StatCard } from "../../../components/StatCard";
import { StatusBadge } from "../../../components/StatusBadge";
import {
  downloadCsvReport,
  extractResults,
  formatCurrency,
  PIE_COLORS,
  type RoleDashboardProps,
} from "./dashboardUtils";

interface InvoiceSummary {
  total_invoices?: number;
  total_billed?: string | number;
  total_revenue?: string | number;
  total_receivables?: string | number;
  overdue_count?: number;
  overdue_amount?: string | number;
  by_status?: Record<string, { count: number; total_amount: string; paid_amount: string }>;
}

interface InvoiceRow {
  id: string;
  invoice_number: string;
  patient_name?: string;
  encounter_type: string;
  total_amount: string | number;
  paid_amount: string | number;
  status: string;
  due_date?: string;
}

interface ClaimRow {
  id: string;
  claim_number: string;
  provider_name?: string;
  policy_number?: string;
  invoice_number?: string;
  claimed_amount: string | number;
  approved_amount: string | number;
  status: string;
}

export const AccountantDashboard: React.FC<RoleDashboardProps> = ({ dashboardData, onRefresh }) => {
  const [summary, setSummary] = useState<InvoiceSummary>({});
  const [invoices, setInvoices] = useState<InvoiceRow[]>([]);
  const [claims, setClaims] = useState<ClaimRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadFinanceData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sumRes, invRes, clmRes] = await Promise.all([
        api.get("/billing/invoices/summary/").catch(() => ({ data: {} })),
        api.get("/billing/invoices/").catch(() => ({ data: { results: [] } })),
        api.get("/insurance/claims/").catch(() => ({ data: { results: [] } })),
      ]);
      setSummary((sumRes.data as InvoiceSummary) || {});
      setInvoices(extractResults<InvoiceRow>(invRes.data));
      setClaims(extractResults<ClaimRow>(clmRes.data));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadFinanceData();
  }, [loadFinanceData]);

  const recordFullPayment = async (invoiceId: string, balance: number) => {
    setBusyId(invoiceId);
    setError(null);
    try {
      await api.post(`/billing/invoices/${invoiceId}/record_payment/`, {
        amount: balance.toFixed(2),
        payment_method: "CARD",
        transaction_ref: `FIN-${Date.now()}`,
      });
      await loadFinanceData();
      onRefresh();
    } catch {
      setError("Could not record payment on invoice.");
    } finally {
      setBusyId(null);
    }
  };

  const adjudicateClaim = async (claimId: string, decision: "APPROVED" | "DENIED") => {
    setBusyId(claimId);
    setError(null);
    try {
      await api.post(`/insurance/claims/${claimId}/adjudicate/`, {
        decision,
        denial_reason: decision === "DENIED" ? "Pending supporting clinical documentation" : "",
      });
      await loadFinanceData();
      onRefresh();
    } catch {
      setError(`Could not adjudicate claim as ${decision}.`);
    } finally {
      setBusyId(null);
    }
  };

  const revenueChartData = (dashboardData.revenue_vs_collections || []).map((row) => ({
    period: (row as Record<string, unknown>).period || row.month || row.label || "",
    billed: Number(row.billed ?? 0),
    collected: Number(row.collected ?? 0),
    pending: Number((row as Record<string, unknown>).pending ?? Math.max(0, Number(row.billed ?? 0) - Number(row.collected ?? 0))),
  }));

  const statusPieData = Object.entries(summary.by_status || {})
    .filter(([, val]) => Number(val.count) > 0)
    .map(([status, val]) => ({ status, count: val.count }));

  const receivableRows = invoices.filter((inv) => {
    const balance = Math.max(0, Number(inv.total_amount ?? 0) - Number(inv.paid_amount ?? 0));
    return balance > 0 && !["CANCELLED", "REFUNDED"].includes((inv.status || "").toUpperCase());
  });

  const openClaims = claims.filter((c) =>
    ["DRAFT", "SUBMITTED", "UNDER_REVIEW"].includes((c.status || "").toUpperCase())
  );

  const invoiceColumns: Column<InvoiceRow>[] = [
    { key: "invoice_number", header: "Invoice #" },
    {
      key: "patient_name",
      header: "Patient",
      render: (r) => <span className="font-semibold text-slate-900">{r.patient_name || "Patient"}</span>,
    },
    { key: "encounter_type", header: "Encounter" },
    { key: "total_amount", header: "Billed", render: (r) => formatCurrency(r.total_amount) },
    {
      key: "balance",
      header: "Balance Due",
      render: (r) => {
        const balance = Math.max(0, Number(r.total_amount ?? 0) - Number(r.paid_amount ?? 0));
        return <span className="font-semibold text-amber-700">{formatCurrency(balance)}</span>;
      },
    },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "action",
      header: "Settle",
      render: (r) => {
        const balance = Math.max(0, Number(r.total_amount ?? 0) - Number(r.paid_amount ?? 0));
        return balance > 0 && r.status !== "CANCELLED" ? (
          <button
            type="button"
            disabled={busyId === r.id}
            onClick={() => recordFullPayment(r.id, balance)}
            className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
          >
            {busyId === r.id ? "Posting..." : "Record Payment"}
          </button>
        ) : null;
      },
    },
  ];

  const claimColumns: Column<ClaimRow>[] = [
    { key: "claim_number", header: "Claim #" },
    { key: "provider_name", header: "Payer" },
    { key: "invoice_number", header: "Invoice #" },
    { key: "claimed_amount", header: "Claimed", render: (r) => formatCurrency(r.claimed_amount) },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "action",
      header: "Adjudicate",
      render: (r) =>
        r.status === "SUBMITTED" || r.status === "UNDER_REVIEW" ? (
          <div className="flex gap-1.5">
            <button
              type="button"
              disabled={busyId === r.id}
              onClick={() => adjudicateClaim(r.id, "APPROVED")}
              className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
            >
              Approve
            </button>
            <button
              type="button"
              disabled={busyId === r.id}
              onClick={() => adjudicateClaim(r.id, "DENIED")}
              className="rounded bg-rose-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
            >
              Deny
            </button>
          </div>
        ) : null,
    },
  ];

  return (
    <div className="space-y-6">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
          <Landmark className="h-4 w-4 text-medicore-600" />
          <span>Billing Ledger & Insurance Claims Control</span>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => downloadCsvReport("financial").catch(() => setError("Failed to export financial CSV."))}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-3.5 w-3.5" /> Export Financial CSV
          </button>
          <Link
            to="/billing"
            className="rounded-lg bg-medicore-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-medicore-700"
          >
            Open Billing & Claims
          </Link>
        </div>
      </div>

      {/* Live Billing Summary KPIs */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Gross Billed"
          value={formatCurrency(summary.total_billed)}
          subtitle={`${summary.total_invoices ?? invoices.length} total invoices`}
          accent="blue"
          icon={<Receipt className="h-5 w-5" />}
        />
        <StatCard
          title="Revenue Collected"
          value={formatCurrency(summary.total_revenue)}
          subtitle="Completed invoice settlements"
          accent="emerald"
          icon={<CreditCard className="h-5 w-5" />}
        />
        <StatCard
          title="Outstanding Receivables"
          value={formatCurrency(summary.total_receivables)}
          subtitle={`${receivableRows.length} open unpaid invoices`}
          accent="amber"
          icon={<Landmark className="h-5 w-5" />}
        />
        <StatCard
          title="Overdue Balance"
          value={formatCurrency(summary.overdue_amount)}
          subtitle={`${summary.overdue_count ?? 0} overdue • ${openClaims.length} open claims`}
          accent="rose"
          icon={<FileWarning className="h-5 w-5" />}
        />
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-700">
          {error}
        </div>
      )}

      {/* Revenue vs Collections & Invoice Status Breakdown */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <ChartCard title="Revenue vs Collections (6 Months)" subtitle="Billed vs collected vs pending">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={revenueChartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="billed" name="Billed ($)" fill="#1d6fe8" radius={[4, 4, 0, 0]} />
                <Bar dataKey="collected" name="Collected ($)" fill="#059669" radius={[4, 4, 0, 0]} />
                <Bar dataKey="pending" name="Pending ($)" fill="#d97706" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>
        </div>

        <ChartCard title="Invoices by Status" subtitle="Count across billing lifecycle">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={statusPieData}
                dataKey="count"
                nameKey="status"
                cx="50%"
                cy="50%"
                outerRadius={85}
                label
              >
                {statusPieData.map((_, i) => (
                  <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Receivables & Open Claims */}
      <div className="grid gap-6 lg:grid-cols-2">
        <DataTable
          title="Outstanding Accounts Receivable"
          loading={loading}
          data={receivableRows.length > 0 ? receivableRows : invoices.slice(0, 8)}
          columns={invoiceColumns}
          emptyMessage="No outstanding receivables."
        />
        <DataTable
          title="Open Insurance Claims"
          loading={loading}
          data={openClaims.length > 0 ? openClaims : claims.slice(0, 8)}
          columns={claimColumns}
          emptyMessage="No open insurance claims awaiting adjudication."
        />
      </div>
    </div>
  );
};

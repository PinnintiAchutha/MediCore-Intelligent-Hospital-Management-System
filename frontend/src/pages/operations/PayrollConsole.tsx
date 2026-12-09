import React, { useEffect, useState } from "react";
import { Banknote, CheckCircle2, Download, Play, Plus } from "lucide-react";
import { api } from "../../api/client";
import { StatCard } from "../../components/StatCard";
import { DataTable, Column } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { StatusBadge } from "../../components/StatusBadge";

interface PayrollRunRow {
  id: string;
  payroll_month: number;
  payroll_year: number;
  status: string;
  total_gross: string | number;
  total_net: string | number;
}

interface PayslipRow {
  id: string;
  payroll_run: string;
  staff_name?: string;
  staff_code?: string;
  basic_salary: string | number;
  allowances: string | number;
  deductions: string | number;
  net_salary: string | number;
}

export const PayrollConsole: React.FC = () => {
  const [runs, setRuns] = useState<PayrollRunRow[]>([]);
  const [payslips, setPayslips] = useState<PayslipRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [periodForm, setPeriodForm] = useState({ payroll_month: 12, payroll_year: 2026 });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [rRes, pRes] = await Promise.all([
        api.get("/hr/payroll-runs/?page_size=25"),
        api.get("/hr/payslips/?page_size=50"),
      ]);
      setRuns(rRes.data?.results ?? rRes.data ?? []);
      setPayslips(pRes.data?.results ?? pRes.data ?? []);
    } catch {
      setError("Unable to load payroll runs and payslips.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, []);

  const createRun = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/hr/payroll-runs/", periodForm);
    setCreateOpen(false);
    await loadData();
  };

  const generatePayslips = async (runId: string) => {
    await api.post(`/hr/payroll-runs/${runId}/generate_payslips/`, {});
    await loadData();
  };

  const approveAndPay = async (runId: string) => {
    await api.post(`/hr/payroll-runs/${runId}/approve_and_pay/`, {});
    await loadData();
  };

  const downloadPdf = async (payslipId: string) => {
    const res = await api.get(`/hr/payslips/${payslipId}/download_payslip/`, { responseType: "blob" });
    const url = URL.createObjectURL(res.data);
    const link = document.createElement("a");
    link.href = url;
    link.download = `payslip_${payslipId}.pdf`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const totalNetDisbursed = runs
    .filter((r) => r.status === "PAID")
    .reduce((acc, r) => acc + Number(r.total_net ?? 0), 0);

  const runColumns: Column<PayrollRunRow>[] = [
    { key: "period", header: "Period", render: (r) => <span className="font-semibold">{`${r.payroll_year}-${String(r.payroll_month).padStart(2, "0")}`}</span> },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    { key: "total_gross", header: "Total Gross", render: (r) => `$${Number(r.total_gross ?? 0).toFixed(2)}` },
    { key: "total_net", header: "Total Net", render: (r) => `$${Number(r.total_net ?? 0).toFixed(2)}` },
    {
      key: "actions",
      header: "Workflow",
      render: (r) => (
        <div className="flex flex-wrap gap-1.5">
          {r.status === "DRAFT" && (
            <button
              type="button"
              onClick={() => void generatePayslips(r.id)}
              className="inline-flex items-center gap-1 rounded bg-indigo-600 px-2.5 py-1 text-xs font-semibold text-white"
            >
              <Play className="h-3 w-3" /> Generate Slips
            </button>
          )}
          {r.status === "PROCESSED" && (
            <button
              type="button"
              onClick={() => void approveAndPay(r.id)}
              className="inline-flex items-center gap-1 rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white"
            >
              <CheckCircle2 className="h-3 w-3" /> Approve & Pay
            </button>
          )}
        </div>
      ),
    },
  ];

  const slipColumns: Column<PayslipRow>[] = [
    { key: "staff_code", header: "Employee", render: (r) => r.staff_name || r.staff_code || r.id.slice(0, 8) },
    { key: "basic_salary", header: "Basic", render: (r) => `$${Number(r.basic_salary ?? 0).toFixed(2)}` },
    { key: "allowances", header: "Allowances", render: (r) => `$${Number(r.allowances ?? 0).toFixed(2)}` },
    { key: "deductions", header: "Deductions", render: (r) => `$${Number(r.deductions ?? 0).toFixed(2)}` },
    { key: "net_salary", header: "Net Pay", render: (r) => <span className="font-semibold">${Number(r.net_salary ?? 0).toFixed(2)}</span> },
    {
      key: "pdf",
      header: "PDF",
      render: (r) => (
        <button
          type="button"
          onClick={() => void downloadPdf(r.id)}
          className="inline-flex items-center gap-1 rounded border border-slate-300 bg-white px-2.5 py-1 text-xs font-semibold text-slate-700"
        >
          <Download className="h-3 w-3" /> Payslip PDF
        </button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Payroll Processing & Payslips</h1>
          <p className="text-sm text-slate-500">
            Generate monthly payroll batches, review deductions, approve disbursements, and export PDF payslips
          </p>
        </div>
        <button
          type="button"
          onClick={() => setCreateOpen(true)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3.5 py-2 text-xs font-semibold text-white"
        >
          <Plus className="h-4 w-4" /> New Payroll Run
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard title="Payroll Runs" value={runs.length} accent="blue" icon={<Banknote className="h-5 w-5" />} />
        <StatCard title="Generated Payslips" value={payslips.length} accent="teal" />
        <StatCard title="Total Net Paid" value={`$${totalNetDisbursed.toFixed(2)}`} accent="emerald" />
      </div>

      <DataTable title="Monthly Payroll Batches" columns={runColumns} data={runs} loading={loading} error={error} />
      <DataTable title="Staff Payslips" columns={slipColumns} data={payslips} loading={loading} />

      <Modal open={createOpen} title="Initialize Payroll Period" onClose={() => setCreateOpen(false)}>
        <form onSubmit={(e) => void createRun(e)} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Month (1–12)</label>
              <input
                type="number"
                min={1}
                max={12}
                required
                value={periodForm.payroll_month}
                onChange={(e) => setPeriodForm({ ...periodForm, payroll_month: Number(e.target.value) })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Year</label>
              <input
                type="number"
                min={2020}
                max={2035}
                required
                value={periodForm.payroll_year}
                onChange={(e) => setPeriodForm({ ...periodForm, payroll_year: Number(e.target.value) })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div className="flex justify-end">
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Create Batch
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

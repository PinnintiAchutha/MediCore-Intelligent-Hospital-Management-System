import { api } from "../../../api/client";
import type { DashboardResponse } from "../../../types";

export interface RoleDashboardProps {
  dashboardData: DashboardResponse;
  onRefresh: () => void;
}

export const PIE_COLORS = ["#1d6fe8", "#0d9488", "#d97706", "#e11d48", "#7c3aed", "#64748b"];

export function extractResults<T = Record<string, unknown>>(payload: unknown): T[] {
  if (Array.isArray(payload)) {
    return payload as T[];
  }
  if (payload && typeof payload === "object" && "results" in payload) {
    const results = (payload as { results?: unknown }).results;
    if (Array.isArray(results)) {
      return results as T[];
    }
  }
  return [];
}

export function formatCurrency(value: unknown): string {
  const num = Number(value ?? 0);
  if (Number.isNaN(num)) return "$0.00";
  return `$${num.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export async function downloadCsvReport(reportType: "clinical" | "financial" | "inventory"): Promise<void> {
  const res = await api.get("/analytics/export-csv/", {
    params: { report_type: reportType },
    responseType: "blob",
  });
  const blob = new Blob([res.data], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `medicore_${reportType}_${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

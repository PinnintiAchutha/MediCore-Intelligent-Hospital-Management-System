import React from "react";
import { ChevronLeft, ChevronRight, Search } from "lucide-react";

export interface Column<T> {
  key: string;
  header: string;
  render?: (row: T) => React.ReactNode;
}

interface DataTableProps<T> {
  title?: string;
  columns: Column<T>[];
  data: T[];
  loading?: boolean;
  error?: string | null;
  search?: string;
  onSearchChange?: (val: string) => void;
  page?: number;
  totalCount?: number;
  pageSize?: number;
  onPageChange?: (page: number) => void;
  actions?: React.ReactNode;
  emptyMessage?: string;
}

export function DataTable<T extends { id?: string | number }>({
  title,
  columns,
  data,
  loading,
  error,
  search,
  onSearchChange,
  page = 1,
  totalCount = 0,
  pageSize = 20,
  onPageChange,
  actions,
  emptyMessage = "No records found.",
}: DataTableProps<T>) {
  const totalPages = Math.max(1, Math.ceil((totalCount || data.length) / pageSize));

  return (
    <div className="rounded-xl border border-slate-200 bg-white shadow-sm">
      {(title || onSearchChange || actions) && (
        <div className="flex flex-col gap-3 border-b border-slate-200 px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
          <div>{title && <h3 className="text-base font-semibold text-slate-900">{title}</h3>}</div>
          <div className="flex flex-wrap items-center gap-3">
            {onSearchChange && (
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  value={search || ""}
                  onChange={(e) => onSearchChange(e.target.value)}
                  placeholder="Search records..."
                  className="rounded-lg border border-slate-300 py-1.5 pl-9 pr-3 text-sm focus:border-medicore-500 focus:outline-none focus:ring-2 focus:ring-medicore-100"
                />
              </div>
            )}
            {actions}
          </div>
        </div>
      )}

      {error && (
        <div className="m-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="space-y-3 p-6">
          {[1, 2, 3, 4].map((n) => (
            <div key={n} className="h-10 animate-pulse rounded bg-slate-100" />
          ))}
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50">
              <tr>
                {columns.map((col) => (
                  <th key={col.key} className="px-4 py-3 text-xs font-semibold uppercase tracking-wider text-slate-600">
                    {col.header}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {data.length === 0 ? (
                <tr>
                  <td colSpan={columns.length} className="px-4 py-8 text-center text-slate-500">
                    {emptyMessage}
                  </td>
                </tr>
              ) : (
                data.map((row, idx) => (
                  <tr key={row.id ?? idx} className="hover:bg-slate-50/70">
                    {columns.map((col) => (
                      <td key={col.key} className="whitespace-nowrap px-4 py-3 text-slate-700">
                        {col.render ? col.render(row) : String((row as Record<string, unknown>)[col.key] ?? "-")}
                      </td>
                    ))}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {onPageChange && totalCount > pageSize && (
        <div className="flex items-center justify-between border-t border-slate-200 px-5 py-3 text-xs text-slate-600">
          <span>
            Page {page} of {totalPages} ({totalCount} total)
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => onPageChange(page - 1)}
              className="inline-flex items-center rounded border border-slate-300 px-2.5 py-1 hover:bg-slate-50 disabled:opacity-40"
            >
              <ChevronLeft className="h-4 w-4" /> Prev
            </button>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => onPageChange(page + 1)}
              className="inline-flex items-center rounded border border-slate-300 px-2.5 py-1 hover:bg-slate-50 disabled:opacity-40"
            >
              Next <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

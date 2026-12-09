import React from "react";

const STATUS_STYLES: Record<string, string> = {
  ACTIVE: "bg-emerald-50 text-emerald-700 border-emerald-200",
  AVAILABLE: "bg-emerald-50 text-emerald-700 border-emerald-200",
  COMPLETED: "bg-emerald-50 text-emerald-700 border-emerald-200",
  PAID: "bg-emerald-50 text-emerald-700 border-emerald-200",
  APPROVED: "bg-emerald-50 text-emerald-700 border-emerald-200",
  VERIFIED: "bg-teal-50 text-teal-700 border-teal-200",
  DISPENSED: "bg-teal-50 text-teal-700 border-teal-200",
  SCHEDULED: "bg-blue-50 text-blue-700 border-blue-200",
  ORDERED: "bg-blue-50 text-blue-700 border-blue-200",
  CHECKED_IN: "bg-indigo-50 text-indigo-700 border-indigo-200",
  IN_PROGRESS: "bg-indigo-50 text-indigo-700 border-indigo-200",
  OCCUPIED: "bg-amber-50 text-amber-700 border-amber-200",
  PENDING: "bg-amber-50 text-amber-700 border-amber-200",
  PARTIALLY_PAID: "bg-amber-50 text-amber-700 border-amber-200",
  WAITING: "bg-amber-50 text-amber-700 border-amber-200",
  CRITICAL: "bg-rose-50 text-rose-700 border-rose-200",
  HIGH: "bg-rose-50 text-rose-700 border-rose-200",
  CANCELLED: "bg-slate-100 text-slate-600 border-slate-200",
  DISCHARGED: "bg-slate-100 text-slate-700 border-slate-200",
  DENIED: "bg-rose-50 text-rose-700 border-rose-200",
  NO_SHOW: "bg-rose-50 text-rose-700 border-rose-200",
};

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const key = (status || "UNKNOWN").toUpperCase();
  const cls = STATUS_STYLES[key] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${cls}`}>
      {key.replace(/_/g, " ")}
    </span>
  );
};

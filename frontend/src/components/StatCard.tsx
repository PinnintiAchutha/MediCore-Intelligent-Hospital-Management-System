import React from "react";

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  accent?: "blue" | "teal" | "emerald" | "amber" | "rose";
  icon?: React.ReactNode;
}

const ACCENTS = {
  blue: "bg-blue-50 text-blue-700 border-blue-200",
  teal: "bg-teal-50 text-teal-700 border-teal-200",
  emerald: "bg-emerald-50 text-emerald-700 border-emerald-200",
  amber: "bg-amber-50 text-amber-700 border-amber-200",
  rose: "bg-rose-50 text-rose-700 border-rose-200",
};

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  subtitle,
  accent = "blue",
  icon,
}) => {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:shadow-md">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{title}</p>
          <p className="mt-2 text-2xl font-bold text-slate-900">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
        </div>
        {icon && <div className={`rounded-lg border p-2.5 ${ACCENTS[accent]}`}>{icon}</div>}
      </div>
    </div>
  );
};

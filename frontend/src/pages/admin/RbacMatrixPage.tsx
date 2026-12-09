import React, { useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { api } from "../../api/client";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";

interface MatrixRow {
  module: string;
  capabilities: Record<
    string,
    {
      view: boolean;
      write: boolean;
      delete: boolean;
      customized: boolean;
    }
  >;
}

interface RbacMatrixResponse {
  roles: string[];
  modules_count: number;
  custom_overrides_applied: number;
  matrix: MatrixRow[];
}

export const RbacMatrixPage: React.FC = () => {
  const [data, setData] = useState<RbacMatrixResponse | null>(null);
  const [roleFilter, setRoleFilter] = useState<string>("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadMatrix = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await api.get("/auth/rbac-matrix/");
        setData(res.data);
      } catch {
        setError("Unable to load effective RBAC capability matrix.");
      } finally {
        setLoading(false);
      }
    };
    void loadMatrix();
  }, []);

  const visibleRoles = data
    ? roleFilter === "ALL"
      ? data.roles
      : data.roles.filter((r) => r === roleFilter)
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">RBAC Capability Matrix</h1>
          <p className="text-sm text-slate-500">
            Effective read/write/delete permissions across all 10 hospital roles and 22 platform modules
          </p>
        </div>
        {data && (
          <select
            aria-label="Filter role"
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold"
          >
            <option value="ALL">All 10 Roles</option>
            {data.roles.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        )}
      </div>

      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div>}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          title="Protected Modules"
          value={data?.modules_count ?? 0}
          accent="blue"
          icon={<ShieldCheck className="h-5 w-5" />}
        />
        <StatCard title="Hospital Roles" value={data?.roles.length ?? 0} accent="teal" />
        <StatCard title="Custom DB Overrides" value={data?.custom_overrides_applied ?? 0} accent="amber" />
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading capability matrix...</div>
        ) : (
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50">
              <tr>
                <th className="px-4 py-3 text-left font-semibold uppercase tracking-wider text-slate-600">Module</th>
                {visibleRoles.map((role) => (
                  <th key={role} className="px-3 py-3 text-center font-semibold uppercase tracking-wider text-slate-600">
                    {role.replace("_", " ")}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(data?.matrix ?? []).map((row) => (
                <tr key={row.module} className="hover:bg-slate-50">
                  <td className="px-4 py-2.5 font-mono font-semibold text-slate-900">{row.module}</td>
                  {visibleRoles.map((role) => {
                    const cap = row.capabilities[role];
                    const badge = cap?.write ? "WRITE" : cap?.view ? "READ" : "NONE";
                    return (
                      <td key={role} className="px-3 py-2.5 text-center">
                        <StatusBadge status={badge} />
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};

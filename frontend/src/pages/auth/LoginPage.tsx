import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import { useAuth } from "../../auth/AuthContext";

const DEMO_USERS = [
  { label: "Super Admin", email: "superadmin@medicore.local" },
  { label: "Hospital Admin", email: "admin@medicore.local" },
  { label: "Doctor", email: "doctor@medicore.local" },
  { label: "Nurse", email: "nurse@medicore.local" },
  { label: "Receptionist", email: "reception@medicore.local" },
  { label: "Pharmacist", email: "pharmacist@medicore.local" },
  { label: "Lab Tech", email: "lab@medicore.local" },
  { label: "Accountant", email: "accountant@medicore.local" },
  { label: "HR Manager", email: "hr@medicore.local" },
  { label: "Patient", email: "patient@medicore.local" },
];

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [needsMfa, setNeedsMfa] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email, password, mfaCode);
      navigate("/dashboard");
    } catch (err: unknown) {
      const resp = (err as { response?: { data?: { detail?: string; mfa_required?: boolean } } })
        ?.response?.data;
      if (resp?.mfa_required) {
        setNeedsMfa(true);
        setError("Enter your 6-digit MFA verification code.");
      } else {
        setError(resp?.detail || "Authentication failed. Check credentials.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-900 via-medicore-900 to-slate-900 p-4">
      <div className="grid w-full max-w-4xl overflow-hidden rounded-2xl bg-white shadow-2xl md:grid-cols-2">
        <div className="flex flex-col justify-between bg-slate-900 p-8 text-white">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full bg-medicore-500/20 px-3 py-1 text-xs font-semibold text-medicore-100">
              <ShieldCheck className="h-4 w-4" /> MediCore Enterprise HMS
            </div>
            <h2 className="mt-5 text-2xl font-bold leading-tight">
              Intelligent Multi-Hospital Clinical & Operations Platform
            </h2>
            <p className="mt-3 text-sm text-slate-300">
              Unified EMR, OPD/IPD, Emergency Triage, Pharmacy, Lab, Billing, HR, and Local AI/ML
              Forecasting with zero external API dependencies.
            </p>
          </div>

          <div className="mt-8">
            <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
              Quick Fill Seeded Demo Accounts (Password: MediCore@2026!)
            </p>
            <div className="grid grid-cols-2 gap-1.5">
              {DEMO_USERS.map((u) => (
                <button
                  key={u.email}
                  type="button"
                  onClick={() => {
                    setEmail(u.email);
                    setPassword("MediCore@2026!");
                  }}
                  className="rounded border border-slate-700 bg-slate-800/70 px-2.5 py-1.5 text-left text-xs text-slate-200 hover:border-medicore-500 hover:bg-slate-800"
                >
                  {u.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="p-8">
          <h3 className="text-xl font-bold text-slate-900">Sign In to MediCore</h3>
          <p className="mt-1 text-sm text-slate-500">
            Access your role-scoped hospital workspace
          </p>

          {error && (
            <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600">
                Email Address
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-medicore-500 focus:outline-none focus:ring-2 focus:ring-medicore-100"
                placeholder="doctor@medicore.local"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600">
                Password
              </label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-medicore-500 focus:outline-none focus:ring-2 focus:ring-medicore-100"
                placeholder="••••••••"
              />
            </div>

            {needsMfa && (
              <div>
                <label className="block text-xs font-semibold uppercase text-slate-600">
                  MFA 6-Digit Code
                </label>
                <input
                  type="text"
                  value={mfaCode}
                  onChange={(e) => setMfaCode(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  placeholder="123456"
                />
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-lg bg-medicore-600 py-2.5 text-sm font-semibold text-white shadow hover:bg-medicore-700 disabled:opacity-50"
            >
              {submitting ? "Authenticating..." : "Sign In"}
            </button>
          </form>

          <p className="mt-6 text-center text-xs text-slate-500">
            New patient?{" "}
            <Link to="/register" className="font-semibold text-medicore-600 hover:underline">
              Create Patient Portal Account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};

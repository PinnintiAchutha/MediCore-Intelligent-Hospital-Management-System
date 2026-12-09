import React, { useEffect, useState } from "react";
import { KeyRound, ShieldCheck } from "lucide-react";
import { api } from "../../api/client";
import { useAuth } from "../../auth/AuthContext";
import { DataTable } from "../../components/DataTable";
import { PageHeader } from "../../components/PageHeader";
import { StatusBadge } from "../../components/StatusBadge";

export const ProfileSecurityPage: React.FC = () => {
  const { user, refreshProfile } = useAuth();
  const [sessions, setSessions] = useState<Array<Record<string, unknown>>>([]);
  const [phone, setPhone] = useState(user?.phone || "");
  const [pwForm, setPwForm] = useState({ current_password: "", new_password: "" });
  const [mfaSecret, setMfaSecret] = useState<string | null>(null);
  const [mfaCode, setMfaCode] = useState("");
  const [message, setMessage] = useState<string | null>(null);

  const loadSessions = async () => {
    try {
      const res = await api.get("/auth/sessions/");
      setSessions(res.data.results ?? []);
    } catch {
      // Ignore
    }
  };

  useEffect(() => {
    loadSessions();
  }, []);

  const updateProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.patch("/auth/me/", { phone });
    await refreshProfile();
    setMessage("Profile updated.");
  };

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/auth/change-password/", pwForm);
    setPwForm({ current_password: "", new_password: "" });
    setMessage("Password updated successfully.");
  };

  const generateMfa = async () => {
    const res = await api.post("/auth/mfa/", { action: "generate" });
    setMfaSecret(res.data.secret_hex);
    setMfaCode(res.data.current_sample_code || "");
  };

  const verifyMfa = async () => {
    await api.post("/auth/mfa/", { action: "verify", code: mfaCode });
    await refreshProfile();
    setMfaSecret(null);
    setMessage("TOTP MFA enabled on your account.");
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Account Profile, MFA & Session Security"
        subtitle={`Signed in as ${user?.email || ""} (${user?.role || ""})`}
      />

      {message && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-800">
          {message}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <form onSubmit={updateProfile} className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-base font-semibold text-slate-900">Contact & Profile</h3>
          <input
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="Phone Number"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-xs font-semibold text-white">
            Save Profile
          </button>
        </form>

        <form onSubmit={changePassword} className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-slate-700" />
            <h3 className="text-base font-semibold text-slate-900">Change Password</h3>
          </div>
          <input
            type="password"
            required
            placeholder="Current Password"
            value={pwForm.current_password}
            onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="password"
            required
            minLength={8}
            placeholder="New Password (min 8 chars)"
            value={pwForm.new_password}
            onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <button type="submit" className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white">
            Rotate Password
          </button>
        </form>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-teal-600" />
            <h3 className="text-base font-semibold text-slate-900">Two-Factor Authentication (TOTP MFA)</h3>
          </div>
          <StatusBadge status={user?.mfa_enabled ? "ACTIVE" : "PENDING"} />
        </div>
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={generateMfa}
            className="rounded-lg bg-teal-600 px-3.5 py-2 text-xs font-semibold text-white"
          >
            Generate MFA Secret
          </button>
          {mfaSecret && (
            <>
              <code className="rounded bg-slate-100 px-2 py-1 text-xs">{mfaSecret}</code>
              <input
                value={mfaCode}
                onChange={(e) => setMfaCode(e.target.value)}
                placeholder="6-digit code"
                className="rounded border border-slate-300 px-2.5 py-1.5 text-xs"
              />
              <button
                type="button"
                onClick={verifyMfa}
                className="rounded-lg bg-medicore-600 px-3 py-1.5 text-xs font-semibold text-white"
              >
                Verify & Activate
              </button>
            </>
          )}
        </div>
      </div>

      <DataTable
        title="Active JWT Sessions"
        data={sessions}
        columns={[
          { key: "ip_address", header: "IP Address" },
          { key: "user_agent", header: "Client" },
          { key: "last_activity_at", header: "Last Activity" },
        ]}
      />
    </div>
  );
};

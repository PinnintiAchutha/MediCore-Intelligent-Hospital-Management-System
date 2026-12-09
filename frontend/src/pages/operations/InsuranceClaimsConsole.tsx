import React, { useEffect, useState } from "react";
import { CheckCircle, FileCheck2, Plus, XCircle } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { PageHeader } from "../../components/PageHeader";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";
import { Tabs } from "../../components/Tabs";
import { formatCurrency } from "../../utils/formatters";

export const InsuranceClaimsConsole: React.FC = () => {
  const [tab, setTab] = useState<"claims" | "policies" | "providers">("claims");
  const [claims, setClaims] = useState<Array<Record<string, unknown>>>([]);
  const [policies, setPolicies] = useState<Array<Record<string, unknown>>>([]);
  const [providers, setProviders] = useState<Array<Record<string, unknown>>>([]);
  const [invoices, setInvoices] = useState<Array<Record<string, unknown>>>([]);
  const [patients, setPatients] = useState<Array<{ id: string; mrn: string; first_name: string; last_name: string }>>([]);
  const [loading, setLoading] = useState(true);
  const [providerModal, setProviderModal] = useState(false);
  const [policyModal, setPolicyModal] = useState(false);
  const [claimModal, setClaimModal] = useState(false);
  const [provForm, setProvForm] = useState({ code: "", name: "", payer_type: "PRIVATE", contact_email: "", contact_phone: "" });
  const [polForm, setPolForm] = useState({
    patient: "",
    provider: "",
    policy_number: "",
    coverage_limit: "250000",
    deductible: "2500",
    valid_from: new Date().toISOString().slice(0, 10),
    valid_to: new Date(Date.now() + 365 * 86400000).toISOString().slice(0, 10),
  });
  const [claimForm, setClaimForm] = useState({ policy: "", invoice: "", claimed_amount: "1000" });

  const loadAll = async () => {
    setLoading(true);
    try {
      const [c, p, pr, inv, pts] = await Promise.all([
        api.get("/insurance/claims/"),
        api.get("/insurance/policies/"),
        api.get("/insurance/providers/"),
        api.get("/billing/invoices/?page_size=50"),
        api.get("/patients/patients/?page_size=50"),
      ]);
      setClaims(c.data.results ?? []);
      setPolicies(p.data.results ?? []);
      setProviders(pr.data.results ?? []);
      setInvoices(inv.data.results ?? []);
      setPatients(pts.data.results ?? []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const submitClaimAction = async (id: string) => {
    await api.post(`/insurance/claims/${id}/submit/`);
    loadAll();
  };

  const adjudicate = async (id: string, decision: "APPROVED" | "DENIED") => {
    await api.post(`/insurance/claims/${id}/adjudicate/`, {
      decision,
      denial_reason: decision === "DENIED" ? "Incomplete clinical justification" : "",
    });
    loadAll();
  };

  const createProvider = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/insurance/providers/", provForm);
    setProviderModal(false);
    loadAll();
  };

  const createPolicy = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/insurance/policies/", polForm);
    setPolicyModal(false);
    loadAll();
  };

  const createClaim = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/insurance/claims/", claimForm);
    setClaimModal(false);
    loadAll();
  };

  const totalClaimed = claims.reduce((sum, c) => sum + Number(c.claimed_amount || 0), 0);
  const totalApproved = claims.reduce((sum, c) => sum + Number(c.approved_amount || 0), 0);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Insurance Payers, Policies & Claims Adjudication"
        subtitle="Manage payer networks, active coverage limits, deductibles, and claims lifecycle"
        actions={
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={() => setProviderModal(true)} className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700">
              <Plus className="h-4 w-4" /> Add Payer
            </button>
            <button type="button" onClick={() => setPolicyModal(true)} className="inline-flex items-center gap-1 rounded-lg bg-teal-600 px-3 py-2 text-xs font-semibold text-white">
              <Plus className="h-4 w-4" /> Enroll Policy
            </button>
            <button type="button" onClick={() => setClaimModal(true)} className="inline-flex items-center gap-1 rounded-lg bg-medicore-600 px-3 py-2 text-xs font-semibold text-white">
              <FileCheck2 className="h-4 w-4" /> File Claim
            </button>
          </div>
        }
      />

      <div className="grid gap-4 sm:grid-cols-4">
        <StatCard title="Active Payers" value={providers.length} accent="blue" />
        <StatCard title="Enrolled Policies" value={policies.length} accent="teal" />
        <StatCard title="Total Claimed" value={formatCurrency(totalClaimed)} accent="amber" />
        <StatCard title="Total Approved" value={formatCurrency(totalApproved)} accent="emerald" />
      </div>

      <Tabs
        activeKey={tab}
        onChange={(k) => setTab(k as "claims" | "policies" | "providers")}
        tabs={[
          { key: "claims", label: "Claims Queue", badge: claims.length },
          { key: "policies", label: "Patient Policies", badge: policies.length },
          { key: "providers", label: "Insurance Payers", badge: providers.length },
        ]}
      />

      {tab === "claims" && (
        <DataTable
          title="Insurance Claims Adjudication"
          loading={loading}
          data={claims}
          columns={[
            { key: "claim_number", header: "Claim #" },
            { key: "claimed_amount", header: "Claimed", render: (r) => formatCurrency(String(r.claimed_amount)) },
            { key: "approved_amount", header: "Approved", render: (r) => formatCurrency(String(r.approved_amount)) },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
            {
              key: "actions",
              header: "Workflow",
              render: (r) => (
                <div className="flex gap-1.5">
                  {r.status === "DRAFT" && (
                    <button type="button" onClick={() => submitClaimAction(String(r.id))} className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white">
                      Submit
                    </button>
                  )}
                  {(r.status === "SUBMITTED" || r.status === "UNDER_REVIEW") && (
                    <>
                      <button type="button" onClick={() => adjudicate(String(r.id), "APPROVED")} className="inline-flex items-center gap-1 rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white">
                        <CheckCircle className="h-3 w-3" /> Approve
                      </button>
                      <button type="button" onClick={() => adjudicate(String(r.id), "DENIED")} className="inline-flex items-center gap-1 rounded bg-rose-600 px-2.5 py-1 text-xs font-semibold text-white">
                        <XCircle className="h-3 w-3" /> Deny
                      </button>
                    </>
                  )}
                </div>
              ),
            },
          ]}
        />
      )}

      {tab === "policies" && (
        <DataTable
          title="Enrolled Insurance Policies"
          loading={loading}
          data={policies}
          columns={[
            { key: "policy_number", header: "Policy #" },
            { key: "coverage_limit", header: "Coverage Limit", render: (r) => formatCurrency(String(r.coverage_limit)) },
            { key: "deductible", header: "Deductible", render: (r) => formatCurrency(String(r.deductible)) },
            { key: "valid_to", header: "Valid Until" },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
          ]}
        />
      )}

      {tab === "providers" && (
        <DataTable
          title="Insurance Payers"
          loading={loading}
          data={providers}
          columns={[
            { key: "code", header: "Code" },
            { key: "name", header: "Payer Name" },
            { key: "payer_type", header: "Type" },
            { key: "contact_email", header: "Email" },
            { key: "contact_phone", header: "Phone" },
          ]}
        />
      )}

      <Modal open={providerModal} title="Add Insurance Payer" onClose={() => setProviderModal(false)}>
        <form onSubmit={createProvider} className="space-y-3">
          <input required placeholder="Payer Code" value={provForm.code} onChange={(e) => setProvForm({ ...provForm, code: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          <input required placeholder="Payer Name" value={provForm.name} onChange={(e) => setProvForm({ ...provForm, name: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          <select value={provForm.payer_type} onChange={(e) => setProvForm({ ...provForm, payer_type: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
            <option value="PRIVATE">Private</option>
            <option value="GOVERNMENT">Government</option>
            <option value="CORPORATE">Corporate</option>
          </select>
          <input placeholder="Contact Email" value={provForm.contact_email} onChange={(e) => setProvForm({ ...provForm, contact_email: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          <div className="flex justify-end"><button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">Save Payer</button></div>
        </form>
      </Modal>

      <Modal open={policyModal} title="Enroll Patient Insurance Policy" onClose={() => setPolicyModal(false)}>
        <form onSubmit={createPolicy} className="space-y-3">
          <select required value={polForm.patient} onChange={(e) => setPolForm({ ...polForm, patient: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
            <option value="">Select Patient...</option>
            {patients.map((p) => <option key={p.id} value={p.id}>{p.mrn} — {p.first_name} {p.last_name}</option>)}
          </select>
          <select required value={polForm.provider} onChange={(e) => setPolForm({ ...polForm, provider: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
            <option value="">Select Payer...</option>
            {providers.map((pr) => <option key={String(pr.id)} value={String(pr.id)}>{String(pr.name)}</option>)}
          </select>
          <input required placeholder="Policy Number" value={polForm.policy_number} onChange={(e) => setPolForm({ ...polForm, policy_number: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          <div className="grid grid-cols-2 gap-3">
            <input type="number" placeholder="Coverage Limit" value={polForm.coverage_limit} onChange={(e) => setPolForm({ ...polForm, coverage_limit: e.target.value })} className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            <input type="number" placeholder="Deductible" value={polForm.deductible} onChange={(e) => setPolForm({ ...polForm, deductible: e.target.value })} className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <div className="flex justify-end"><button type="submit" className="rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white">Enroll Policy</button></div>
        </form>
      </Modal>

      <Modal open={claimModal} title="File New Insurance Claim" onClose={() => setClaimModal(false)}>
        <form onSubmit={createClaim} className="space-y-3">
          <select required value={claimForm.policy} onChange={(e) => setClaimForm({ ...claimForm, policy: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
            <option value="">Select Policy...</option>
            {policies.map((p) => <option key={String(p.id)} value={String(p.id)}>{String(p.policy_number)}</option>)}
          </select>
          <select required value={claimForm.invoice} onChange={(e) => setClaimForm({ ...claimForm, invoice: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
            <option value="">Select Invoice...</option>
            {invoices.map((i) => <option key={String(i.id)} value={String(i.id)}>{String(i.invoice_number)} — ${String(i.total_amount)}</option>)}
          </select>
          <input type="number" step="0.01" required placeholder="Claimed Amount" value={claimForm.claimed_amount} onChange={(e) => setClaimForm({ ...claimForm, claimed_amount: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          <div className="flex justify-end"><button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">Create Claim</button></div>
        </form>
      </Modal>
    </div>
  );
};

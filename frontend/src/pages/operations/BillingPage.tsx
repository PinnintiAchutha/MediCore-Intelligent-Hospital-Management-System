import React, { useEffect, useState } from "react";
import { Building2, CreditCard, FileText, Plus, ShieldCheck, Trash2 } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { StatusBadge } from "../../components/StatusBadge";

interface Invoice {
  id: string;
  invoice_number: string;
  patient: string;
  patient_display?: string;
  patient_name?: string;
  encounter_type: string;
  encounter_ref?: string;
  subtotal: string | number;
  discount_amount: string | number;
  tax_amount: string | number;
  total_amount: string | number;
  paid_amount: string | number;
  balance_due?: string | number;
  status: string;
  due_date?: string | null;
}

interface Payment {
  id: string;
  payment_number: string;
  invoice_number?: string;
  patient_display?: string;
  amount: string | number;
  payment_method: string;
  transaction_ref: string;
  received_by_name?: string;
  paid_at?: string;
  status: string;
}

interface InsuranceProvider {
  id: string;
  code: string;
  name: string;
  payer_type: string;
  contact_email: string;
  contact_phone: string;
  claim_portal_url?: string;
}

interface InsurancePolicy {
  id: string;
  patient: string;
  patient_display?: string;
  provider: string;
  provider_name?: string;
  policy_number: string;
  group_number?: string;
  coverage_limit: string | number;
  deductible: string | number;
  valid_from: string;
  valid_to: string;
  status: string;
}

interface InsuranceClaim {
  id: string;
  claim_number: string;
  policy: string;
  policy_number?: string;
  provider_name?: string;
  invoice: string;
  invoice_number?: string;
  claimed_amount: string | number;
  approved_amount: string | number;
  status: string;
  denial_reason?: string;
}

interface PatientOption {
  id: string;
  mrn: string;
  first_name: string;
  last_name: string;
}

interface InvoiceLineDraft {
  service_type: string;
  description: string;
  quantity: number;
  unit_price: string;
}

const ENCOUNTER_TYPES = ["OPD", "IPD", "ER", "PHARMACY", "LAB", "RADIOLOGY", "SURGERY"] as const;
const INVOICE_STATUSES = ["DRAFT", "ISSUED", "PARTIALLY_PAID", "PAID", "OVERDUE", "CANCELLED", "REFUNDED"] as const;
const PAYMENT_METHODS = ["CASH", "CARD", "UPI", "BANK_TRANSFER", "INSURANCE"] as const;
const PAYER_TYPES = ["PRIVATE", "GOVERNMENT", "CORPORATE"] as const;
const POLICY_STATUSES = ["ACTIVE", "EXPIRED", "SUSPENDED"] as const;
const CLAIM_STATUSES = [
  "DRAFT",
  "SUBMITTED",
  "UNDER_REVIEW",
  "APPROVED",
  "PARTIALLY_APPROVED",
  "DENIED",
  "SETTLED",
] as const;
const ADJUDICATION_DECISIONS = [
  "UNDER_REVIEW",
  "APPROVED",
  "PARTIALLY_APPROVED",
  "DENIED",
  "SETTLED",
] as const;

function extractError(err: unknown, fallback: string): string {
  const data = (err as { response?: { data?: Record<string, unknown> } })?.response?.data;
  if (!data) return fallback;
  if (typeof data.detail === "string") return data.detail;
  const firstEntry = Object.entries(data).find(([k]) => k !== "error");
  if (firstEntry) {
    const [field, val] = firstEntry;
    if (Array.isArray(val) && val.length > 0) return `${field}: ${String(val[0])}`;
    if (typeof val === "string") return `${field}: ${val}`;
  }
  return fallback;
}

const emptyInvoiceLine = (): InvoiceLineDraft => ({
  service_type: "CONSULTATION",
  description: "",
  quantity: 1,
  unit_price: "100.00",
});

export const BillingPage: React.FC = () => {
  const [tab, setTab] = useState<"invoices" | "payments" | "claims" | "insurance">("invoices");
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [payments, setPayments] = useState<Payment[]>([]);
  const [claims, setClaims] = useState<InsuranceClaim[]>([]);
  const [providers, setProviders] = useState<InsuranceProvider[]>([]);
  const [policies, setPolicies] = useState<InsurancePolicy[]>([]);
  const [patients, setPatients] = useState<PatientOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalError, setModalError] = useState<string | null>(null);

  // Search & filters
  const [invSearch, setInvSearch] = useState("");
  const [invStatusFilter, setInvStatusFilter] = useState("");
  const [invEncounterFilter, setInvEncounterFilter] = useState("");
  const [paySearch, setPaySearch] = useState("");
  const [payMethodFilter, setPayMethodFilter] = useState("");
  const [claimSearch, setClaimSearch] = useState("");
  const [claimStatusFilter, setClaimStatusFilter] = useState("");
  const [providerSearch, setProviderSearch] = useState("");
  const [policySearch, setPolicySearch] = useState("");

  // Modals
  const [invModalOpen, setInvModalOpen] = useState(false);
  const [paymentModalInvoice, setPaymentModalInvoice] = useState<Invoice | null>(null);
  const [providerModalOpen, setProviderModalOpen] = useState(false);
  const [policyModalOpen, setPolicyModalOpen] = useState(false);
  const [claimModalOpen, setClaimModalOpen] = useState(false);
  const [adjudicateClaimObj, setAdjudicateClaimObj] = useState<InsuranceClaim | null>(null);

  // Forms
  const [invForm, setInvForm] = useState({
    patient: "",
    encounter_type: "OPD",
    encounter_ref: "",
    discount_amount: "0.00",
    tax_amount: "0.00",
    due_date: new Date(Date.now() + 14 * 86400000).toISOString().slice(0, 10),
    status: "ISSUED",
    notes: "",
  });
  const [invLines, setInvLines] = useState<InvoiceLineDraft[]>([emptyInvoiceLine()]);

  const [paymentForm, setPaymentForm] = useState({
    amount: "0.00",
    payment_method: "CARD",
    transaction_ref: "",
  });

  const [providerForm, setProviderForm] = useState({
    code: "",
    name: "",
    payer_type: "PRIVATE",
    contact_email: "",
    contact_phone: "",
    claim_portal_url: "",
  });

  const [policyForm, setPolicyForm] = useState({
    patient: "",
    provider: "",
    policy_number: "",
    group_number: "",
    coverage_limit: "50000.00",
    deductible: "500.00",
    valid_from: new Date().toISOString().slice(0, 10),
    valid_to: new Date(Date.now() + 365 * 86400000).toISOString().slice(0, 10),
    status: "ACTIVE",
  });

  const [claimForm, setClaimForm] = useState({
    invoice: "",
    policy: "",
    claimed_amount: "",
    submit_immediately: true,
  });

  const [adjForm, setAdjForm] = useState({
    decision: "APPROVED",
    approved_amount: "",
    denial_reason: "",
  });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const invParams: Record<string, string> = {};
      if (invSearch) invParams.search = invSearch;
      if (invStatusFilter) invParams.status = invStatusFilter;
      if (invEncounterFilter) invParams.encounter_type = invEncounterFilter;

      const payParams: Record<string, string> = {};
      if (paySearch) payParams.search = paySearch;
      if (payMethodFilter) payParams.payment_method = payMethodFilter;

      const claimParams: Record<string, string> = {};
      if (claimSearch) claimParams.search = claimSearch;
      if (claimStatusFilter) claimParams.status = claimStatusFilter;

      const [inv, pay, clm, prov, pol, pts] = await Promise.all([
        api.get("/billing/invoices/", { params: invParams }),
        api.get("/billing/payments/", { params: payParams }),
        api.get("/insurance/claims/", { params: claimParams }),
        api.get("/insurance/providers/", { params: providerSearch ? { search: providerSearch } : {} }),
        api.get("/insurance/policies/", { params: policySearch ? { search: policySearch } : {} }),
        api.get("/patients/patients/?page_size=100").catch(() => ({ data: { results: [] } })),
      ]);
      setInvoices(inv.data.results ?? []);
      setPayments(pay.data.results ?? []);
      setClaims(clm.data.results ?? []);
      setProviders(prov.data.results ?? []);
      setPolicies(pol.data.results ?? []);
      setPatients(pts.data.results ?? []);
    } catch {
      setError("Failed to load billing and insurance data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [
    invSearch,
    invStatusFilter,
    invEncounterFilter,
    paySearch,
    payMethodFilter,
    claimSearch,
    claimStatusFilter,
    providerSearch,
    policySearch,
  ]);

  const handleCreateInvoice = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    const validLines = invLines.filter((l) => l.description.trim());
    if (validLines.length === 0) {
      setModalError("Add at least one billable line item.");
      return;
    }
    try {
      await api.post("/billing/invoices/", {
        patient: invForm.patient,
        encounter_type: invForm.encounter_type,
        encounter_ref: invForm.encounter_ref,
        discount_amount: Number(invForm.discount_amount || 0),
        tax_amount: Number(invForm.tax_amount || 0),
        due_date: invForm.due_date || null,
        status: invForm.status,
        notes: invForm.notes,
        items: validLines.map((l) => ({
          service_type: l.service_type,
          description: l.description,
          quantity: Number(l.quantity),
          unit_price: Number(l.unit_price),
        })),
      });
      setInvModalOpen(false);
      setInvForm({
        patient: "",
        encounter_type: "OPD",
        encounter_ref: "",
        discount_amount: "0.00",
        tax_amount: "0.00",
        due_date: new Date(Date.now() + 14 * 86400000).toISOString().slice(0, 10),
        status: "ISSUED",
        notes: "",
      });
      setInvLines([emptyInvoiceLine()]);
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to create invoice."));
    }
  };

  const issueInvoice = async (id: string) => {
    setError(null);
    try {
      await api.post(`/billing/invoices/${id}/issue/`, {});
      loadData();
    } catch (err: unknown) {
      setError(extractError(err, "Failed to issue invoice."));
    }
  };

  const openPaymentModal = (inv: Invoice) => {
    const balance = Math.max(0, Number(inv.total_amount) - Number(inv.paid_amount));
    setModalError(null);
    setPaymentForm({
      amount: balance.toFixed(2),
      payment_method: "CARD",
      transaction_ref: `TXN-${Date.now()}`,
    });
    setPaymentModalInvoice(inv);
  };

  const handleRecordPayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!paymentModalInvoice) return;
    setModalError(null);
    try {
      await api.post(`/billing/invoices/${paymentModalInvoice.id}/record_payment/`, {
        amount: Number(paymentForm.amount),
        payment_method: paymentForm.payment_method,
        transaction_ref: paymentForm.transaction_ref,
      });
      setPaymentModalInvoice(null);
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to record payment."));
    }
  };

  const handleAddProvider = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await api.post("/insurance/providers/", providerForm);
      setProviderModalOpen(false);
      setProviderForm({
        code: "",
        name: "",
        payer_type: "PRIVATE",
        contact_email: "",
        contact_phone: "",
        claim_portal_url: "",
      });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to add insurance provider."));
    }
  };

  const handleAddPolicy = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await api.post("/insurance/policies/", {
        ...policyForm,
        coverage_limit: Number(policyForm.coverage_limit),
        deductible: Number(policyForm.deductible),
      });
      setPolicyModalOpen(false);
      setPolicyForm({
        patient: "",
        provider: "",
        policy_number: "",
        group_number: "",
        coverage_limit: "50000.00",
        deductible: "500.00",
        valid_from: new Date().toISOString().slice(0, 10),
        valid_to: new Date(Date.now() + 365 * 86400000).toISOString().slice(0, 10),
        status: "ACTIVE",
      });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to add insurance policy."));
    }
  };

  const handleCreateClaim = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      const res = await api.post("/insurance/claims/", {
        invoice: claimForm.invoice,
        policy: claimForm.policy,
        claimed_amount: Number(claimForm.claimed_amount),
      });
      if (claimForm.submit_immediately && res.data?.id) {
        await api.post(`/insurance/claims/${res.data.id}/submit/`, {});
      }
      setClaimModalOpen(false);
      setClaimForm({ invoice: "", policy: "", claimed_amount: "", submit_immediately: true });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to create/submit insurance claim."));
    }
  };

  const submitDraftClaim = async (claimId: string) => {
    setError(null);
    try {
      await api.post(`/insurance/claims/${claimId}/submit/`, {});
      loadData();
    } catch (err: unknown) {
      setError(extractError(err, "Failed to submit claim."));
    }
  };

  const openAdjudicateModal = (claim: InsuranceClaim) => {
    setModalError(null);
    setAdjForm({
      decision: "APPROVED",
      approved_amount: String(claim.claimed_amount),
      denial_reason: "",
    });
    setAdjudicateClaimObj(claim);
  };

  const handleAdjudicateClaim = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!adjudicateClaimObj) return;
    setModalError(null);
    try {
      const payload: Record<string, unknown> = {
        decision: adjForm.decision,
        denial_reason: adjForm.denial_reason,
      };
      if (adjForm.decision !== "DENIED" && adjForm.approved_amount !== "") {
        payload.approved_amount = Number(adjForm.approved_amount);
      }
      await api.post(`/insurance/claims/${adjudicateClaimObj.id}/adjudicate/`, payload);
      setAdjudicateClaimObj(null);
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to adjudicate claim."));
    }
  };

  const selectedClaimInvoice = invoices.find((i) => i.id === claimForm.invoice);
  const matchingPolicies = selectedClaimInvoice
    ? policies.filter((p) => p.patient === selectedClaimInvoice.patient)
    : policies;

  const computedSubtotal = invLines.reduce(
    (sum, l) => sum + Number(l.quantity || 0) * Number(l.unit_price || 0),
    0
  );
  const computedTotal = Math.max(
    0,
    computedSubtotal - Number(invForm.discount_amount || 0) + Number(invForm.tax_amount || 0)
  );

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {(
            [
              ["invoices", "Billing Invoices"],
              ["payments", "Payment Ledger"],
              ["claims", "Insurance Claims"],
              ["insurance", "Insurance Providers & Policies"],
            ] as const
          ).map(([k, label]) => (
            <button
              key={k}
              type="button"
              onClick={() => setTab(k)}
              className={`rounded-lg px-4 py-2 text-xs font-semibold ${
                tab === k ? "bg-medicore-600 text-white" : "border border-slate-200 bg-white text-slate-700"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => {
              setModalError(null);
              setInvModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3 py-2 text-xs font-semibold text-white hover:bg-medicore-700"
          >
            <Plus className="h-4 w-4" /> Create Invoice
          </button>
          <button
            type="button"
            onClick={() => {
              setModalError(null);
              setClaimModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <FileText className="h-4 w-4" /> Submit Claim
          </button>
        </div>
      </div>

      {tab === "invoices" && (
        <DataTable
          title="Patient Invoices & Receivables"
          loading={loading}
          error={error}
          data={invoices}
          search={invSearch}
          onSearchChange={setInvSearch}
          actions={
            <div className="flex flex-wrap gap-2">
              <select
                value={invStatusFilter}
                onChange={(e) => setInvStatusFilter(e.target.value)}
                className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
              >
                <option value="">All Statuses</option>
                {INVOICE_STATUSES.map((s) => (
                  <option key={s} value={s}>
                    {s.replace(/_/g, " ")}
                  </option>
                ))}
              </select>
              <select
                value={invEncounterFilter}
                onChange={(e) => setInvEncounterFilter(e.target.value)}
                className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
              >
                <option value="">All Encounters</option>
                {ENCOUNTER_TYPES.map((et) => (
                  <option key={et} value={et}>
                    {et}
                  </option>
                ))}
              </select>
            </div>
          }
          columns={[
            { key: "invoice_number", header: "Invoice #" },
            {
              key: "patient_display",
              header: "Patient",
              render: (r) => r.patient_display || r.patient_name || r.patient,
            },
            { key: "encounter_type", header: "Encounter" },
            { key: "total_amount", header: "Total ($)" },
            { key: "paid_amount", header: "Paid ($)" },
            {
              key: "balance",
              header: "Balance ($)",
              render: (r) => Math.max(0, Number(r.total_amount) - Number(r.paid_amount)).toFixed(2),
            },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
            {
              key: "actions",
              header: "Action",
              render: (r) => {
                const balance = Math.max(0, Number(r.total_amount) - Number(r.paid_amount));
                return (
                  <div className="flex flex-wrap gap-1.5">
                    {r.status === "DRAFT" && (
                      <button
                        type="button"
                        onClick={() => issueInvoice(String(r.id))}
                        className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white"
                      >
                        Issue
                      </button>
                    )}
                    {balance > 0 && r.status !== "CANCELLED" && r.status !== "REFUNDED" && (
                      <button
                        type="button"
                        onClick={() => openPaymentModal(r)}
                        className="inline-flex items-center gap-1 rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-emerald-700"
                      >
                        <CreditCard className="h-3.5 w-3.5" /> Record Payment
                      </button>
                    )}
                  </div>
                );
              },
            },
          ]}
        />
      )}

      {tab === "payments" && (
        <DataTable
          title="Recorded Payments"
          loading={loading}
          error={error}
          data={payments}
          search={paySearch}
          onSearchChange={setPaySearch}
          actions={
            <select
              value={payMethodFilter}
              onChange={(e) => setPayMethodFilter(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="">All Methods</option>
              {PAYMENT_METHODS.map((pm) => (
                <option key={pm} value={pm}>
                  {pm.replace(/_/g, " ")}
                </option>
              ))}
            </select>
          }
          columns={[
            { key: "payment_number", header: "Payment #" },
            { key: "invoice_number", header: "Invoice #" },
            { key: "patient_display", header: "Patient" },
            { key: "amount", header: "Amount ($)" },
            { key: "payment_method", header: "Method" },
            { key: "transaction_ref", header: "Reference" },
            { key: "received_by_name", header: "Received By" },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
          ]}
        />
      )}

      {tab === "claims" && (
        <DataTable
          title="Insurance Claims & Adjudication"
          loading={loading}
          error={error}
          data={claims}
          search={claimSearch}
          onSearchChange={setClaimSearch}
          actions={
            <div className="flex flex-wrap gap-2">
              <select
                value={claimStatusFilter}
                onChange={(e) => setClaimStatusFilter(e.target.value)}
                className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
              >
                <option value="">All Statuses</option>
                {CLAIM_STATUSES.map((s) => (
                  <option key={s} value={s}>
                    {s.replace(/_/g, " ")}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={() => {
                  setModalError(null);
                  setClaimModalOpen(true);
                }}
                className="inline-flex items-center gap-1 rounded-lg bg-medicore-600 px-3 py-1.5 text-xs font-semibold text-white"
              >
                <Plus className="h-3.5 w-3.5" /> New Claim
              </button>
            </div>
          }
          columns={[
            { key: "claim_number", header: "Claim #" },
            { key: "invoice_number", header: "Invoice #" },
            { key: "provider_name", header: "Provider" },
            { key: "policy_number", header: "Policy #" },
            { key: "claimed_amount", header: "Claimed ($)" },
            { key: "approved_amount", header: "Approved ($)" },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
            {
              key: "actions",
              header: "Workflow",
              render: (r) => (
                <div className="flex gap-1.5">
                  {r.status === "DRAFT" && (
                    <button
                      type="button"
                      onClick={() => submitDraftClaim(String(r.id))}
                      className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white"
                    >
                      Submit
                    </button>
                  )}
                  {(r.status === "SUBMITTED" ||
                    r.status === "UNDER_REVIEW" ||
                    r.status === "APPROVED" ||
                    r.status === "PARTIALLY_APPROVED") && (
                    <button
                      type="button"
                      onClick={() => openAdjudicateModal(r)}
                      className="rounded bg-indigo-600 px-2.5 py-1 text-xs font-semibold text-white"
                    >
                      Adjudicate
                    </button>
                  )}
                </div>
              ),
            },
          ]}
        />
      )}

      {tab === "insurance" && (
        <div className="space-y-6">
          <DataTable
            title="Insurance Providers & Payers"
            loading={loading}
            error={error}
            data={providers}
            search={providerSearch}
            onSearchChange={setProviderSearch}
            actions={
              <button
                type="button"
                onClick={() => {
                  setModalError(null);
                  setProviderModalOpen(true);
                }}
                className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3 py-1.5 text-xs font-semibold text-white"
              >
                <Building2 className="h-4 w-4" /> Add Provider
              </button>
            }
            columns={[
              { key: "code", header: "Code" },
              { key: "name", header: "Provider Name" },
              { key: "payer_type", header: "Payer Type" },
              { key: "contact_email", header: "Email" },
              { key: "contact_phone", header: "Phone" },
            ]}
          />

          <DataTable
            title="Patient Insurance Policies"
            loading={loading}
            data={policies}
            search={policySearch}
            onSearchChange={setPolicySearch}
            actions={
              <button
                type="button"
                onClick={() => {
                  setModalError(null);
                  setPolicyModalOpen(true);
                }}
                className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white"
              >
                <ShieldCheck className="h-4 w-4" /> Add Policy
              </button>
            }
            columns={[
              { key: "policy_number", header: "Policy #" },
              { key: "patient_display", header: "Patient" },
              { key: "provider_name", header: "Provider" },
              { key: "coverage_limit", header: "Coverage ($)" },
              { key: "deductible", header: "Deductible ($)" },
              {
                key: "validity",
                header: "Validity",
                render: (r) => `${r.valid_from} → ${r.valid_to}`,
              },
              { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
            ]}
          />
        </div>
      )}

      {/* Create Invoice Modal */}
      <Modal open={invModalOpen} title="Create Patient Invoice" onClose={() => setInvModalOpen(false)}>
        <form onSubmit={handleCreateInvoice} className="space-y-4">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {modalError}
            </div>
          )}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <select
              required
              value={invForm.patient}
              onChange={(e) => setInvForm({ ...invForm, patient: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:col-span-2"
            >
              <option value="">Select Patient...</option>
              {patients.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.mrn} — {p.first_name} {p.last_name}
                </option>
              ))}
            </select>
            <select
              value={invForm.encounter_type}
              onChange={(e) => setInvForm({ ...invForm, encounter_type: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {ENCOUNTER_TYPES.map((et) => (
                <option key={et} value={et}>
                  {et}
                </option>
              ))}
            </select>
            <input
              placeholder="Encounter Reference (optional)"
              value={invForm.encounter_ref}
              onChange={(e) => setInvForm({ ...invForm, encounter_ref: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Due Date</label>
              <input
                type="date"
                value={invForm.due_date}
                onChange={(e) => setInvForm({ ...invForm, due_date: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Initial Status</label>
              <select
                value={invForm.status}
                onChange={(e) => setInvForm({ ...invForm, status: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="ISSUED">Issued</option>
                <option value="DRAFT">Draft</option>
              </select>
            </div>
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-600">
                Billable Line Items
              </span>
              <button
                type="button"
                onClick={() => setInvLines((prev) => [...prev, emptyInvoiceLine()])}
                className="inline-flex items-center gap-1 rounded border border-medicore-300 bg-medicore-50 px-2.5 py-1 text-xs font-semibold text-medicore-700"
              >
                <Plus className="h-3.5 w-3.5" /> Add Item
              </button>
            </div>
            {invLines.map((line, idx) => (
              <div key={idx} className="grid grid-cols-12 items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 p-2">
                <input
                  required
                  placeholder="Service"
                  value={line.service_type}
                  onChange={(e) =>
                    setInvLines((prev) =>
                      prev.map((x, i) => (i === idx ? { ...x, service_type: e.target.value } : x))
                    )
                  }
                  className="col-span-3 rounded border border-slate-300 bg-white px-2 py-1.5 text-xs"
                />
                <input
                  required
                  placeholder="Description"
                  value={line.description}
                  onChange={(e) =>
                    setInvLines((prev) =>
                      prev.map((x, i) => (i === idx ? { ...x, description: e.target.value } : x))
                    )
                  }
                  className="col-span-4 rounded border border-slate-300 bg-white px-2 py-1.5 text-xs"
                />
                <input
                  type="number"
                  min="1"
                  step="1"
                  required
                  placeholder="Qty"
                  value={line.quantity}
                  onChange={(e) =>
                    setInvLines((prev) =>
                      prev.map((x, i) => (i === idx ? { ...x, quantity: Number(e.target.value) } : x))
                    )
                  }
                  className="col-span-2 rounded border border-slate-300 bg-white px-2 py-1.5 text-xs"
                />
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  required
                  placeholder="Price"
                  value={line.unit_price}
                  onChange={(e) =>
                    setInvLines((prev) =>
                      prev.map((x, i) => (i === idx ? { ...x, unit_price: e.target.value } : x))
                    )
                  }
                  className="col-span-2 rounded border border-slate-300 bg-white px-2 py-1.5 text-xs"
                />
                <div className="col-span-1 flex justify-end">
                  {invLines.length > 1 && (
                    <button
                      type="button"
                      onClick={() => setInvLines((prev) => prev.filter((_, i) => i !== idx))}
                      className="rounded p-1 text-rose-600 hover:bg-rose-50"
                      aria-label="Remove line"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Discount ($)</label>
              <input
                type="number"
                min="0"
                step="0.01"
                value={invForm.discount_amount}
                onChange={(e) => setInvForm({ ...invForm, discount_amount: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Tax ($)</label>
              <input
                type="number"
                min="0"
                step="0.01"
                value={invForm.tax_amount}
                onChange={(e) => setInvForm({ ...invForm, tax_amount: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="flex items-center justify-between rounded-lg bg-slate-100 px-3 py-2 text-xs font-semibold text-slate-700">
            <span>Subtotal: ${computedSubtotal.toFixed(2)}</span>
            <span>Estimated Total: ${computedTotal.toFixed(2)}</span>
          </div>

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setInvModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Create Invoice
            </button>
          </div>
        </form>
      </Modal>

      {/* Custom Payment Modal */}
      <Modal
        open={Boolean(paymentModalInvoice)}
        title={`Record Payment${paymentModalInvoice ? ` — ${paymentModalInvoice.invoice_number}` : ""}`}
        onClose={() => setPaymentModalInvoice(null)}
      >
        {paymentModalInvoice && (
          <form onSubmit={handleRecordPayment} className="space-y-4">
            {modalError && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                {modalError}
              </div>
            )}
            <div className="rounded-lg bg-slate-50 p-3 text-xs text-slate-600">
              Total: <strong>${Number(paymentModalInvoice.total_amount).toFixed(2)}</strong> | Paid:{" "}
              <strong>${Number(paymentModalInvoice.paid_amount).toFixed(2)}</strong> | Remaining Balance:{" "}
              <strong className="text-slate-900">
                ${Math.max(0, Number(paymentModalInvoice.total_amount) - Number(paymentModalInvoice.paid_amount)).toFixed(2)}
              </strong>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Payment Amount ($)</label>
              <input
                type="number"
                step="0.01"
                min="0.01"
                max={Math.max(0.01, Number(paymentModalInvoice.total_amount) - Number(paymentModalInvoice.paid_amount))}
                required
                value={paymentForm.amount}
                onChange={(e) => setPaymentForm({ ...paymentForm, amount: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Payment Method</label>
              <select
                value={paymentForm.payment_method}
                onChange={(e) => setPaymentForm({ ...paymentForm, payment_method: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {PAYMENT_METHODS.map((pm) => (
                  <option key={pm} value={pm}>
                    {pm.replace(/_/g, " ")}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Transaction Reference</label>
              <input
                placeholder="Receipt / Gateway Ref"
                value={paymentForm.transaction_ref}
                onChange={(e) => setPaymentForm({ ...paymentForm, transaction_ref: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setPaymentModalInvoice(null)}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
              >
                Cancel
              </button>
              <button type="submit" className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white">
                Confirm Payment
              </button>
            </div>
          </form>
        )}
      </Modal>

      {/* Add Insurance Provider Modal */}
      <Modal open={providerModalOpen} title="Add Insurance Provider" onClose={() => setProviderModalOpen(false)}>
        <form onSubmit={handleAddProvider} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 sm:col-span-2">
              {modalError}
            </div>
          )}
          <input
            required
            placeholder="Provider Code (e.g. AETNA)"
            value={providerForm.code}
            onChange={(e) => setProviderForm({ ...providerForm, code: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            required
            placeholder="Provider Name"
            value={providerForm.name}
            onChange={(e) => setProviderForm({ ...providerForm, name: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <select
            value={providerForm.payer_type}
            onChange={(e) => setProviderForm({ ...providerForm, payer_type: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {PAYER_TYPES.map((pt) => (
              <option key={pt} value={pt}>
                {pt}
              </option>
            ))}
          </select>
          <input
            placeholder="Contact Phone"
            value={providerForm.contact_phone}
            onChange={(e) => setProviderForm({ ...providerForm, contact_phone: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="email"
            placeholder="Contact Email"
            value={providerForm.contact_email}
            onChange={(e) => setProviderForm({ ...providerForm, contact_email: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="url"
            placeholder="Claim Portal URL (optional)"
            value={providerForm.claim_portal_url}
            onChange={(e) => setProviderForm({ ...providerForm, claim_portal_url: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex justify-end gap-2 sm:col-span-2">
            <button
              type="button"
              onClick={() => setProviderModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Save Provider
            </button>
          </div>
        </form>
      </Modal>

      {/* Add Insurance Policy Modal */}
      <Modal open={policyModalOpen} title="Enroll Patient Insurance Policy" onClose={() => setPolicyModalOpen(false)}>
        <form onSubmit={handleAddPolicy} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 sm:col-span-2">
              {modalError}
            </div>
          )}
          <select
            required
            value={policyForm.patient}
            onChange={(e) => setPolicyForm({ ...policyForm, patient: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Patient...</option>
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.mrn} — {p.first_name} {p.last_name}
              </option>
            ))}
          </select>
          <select
            required
            value={policyForm.provider}
            onChange={(e) => setPolicyForm({ ...policyForm, provider: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Insurance Provider...</option>
            {providers.map((pr) => (
              <option key={pr.id} value={pr.id}>
                {pr.code} — {pr.name}
              </option>
            ))}
          </select>
          <input
            required
            placeholder="Policy Number"
            value={policyForm.policy_number}
            onChange={(e) => setPolicyForm({ ...policyForm, policy_number: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            placeholder="Group Number (optional)"
            value={policyForm.group_number}
            onChange={(e) => setPolicyForm({ ...policyForm, group_number: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Coverage Limit ($)</label>
            <input
              type="number"
              step="0.01"
              min="0"
              required
              value={policyForm.coverage_limit}
              onChange={(e) => setPolicyForm({ ...policyForm, coverage_limit: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Deductible ($)</label>
            <input
              type="number"
              step="0.01"
              min="0"
              required
              value={policyForm.deductible}
              onChange={(e) => setPolicyForm({ ...policyForm, deductible: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Valid From</label>
            <input
              type="date"
              required
              value={policyForm.valid_from}
              onChange={(e) => setPolicyForm({ ...policyForm, valid_from: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Valid To</label>
            <input
              type="date"
              required
              value={policyForm.valid_to}
              onChange={(e) => setPolicyForm({ ...policyForm, valid_to: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <select
            value={policyForm.status}
            onChange={(e) => setPolicyForm({ ...policyForm, status: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:col-span-2"
          >
            {POLICY_STATUSES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <div className="flex justify-end gap-2 sm:col-span-2">
            <button
              type="button"
              onClick={() => setPolicyModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white">
              Save Policy
            </button>
          </div>
        </form>
      </Modal>

      {/* Submit Insurance Claim Modal */}
      <Modal open={claimModalOpen} title="Create & Submit Insurance Claim" onClose={() => setClaimModalOpen(false)}>
        <form onSubmit={handleCreateClaim} className="space-y-4">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {modalError}
            </div>
          )}
          <select
            required
            value={claimForm.invoice}
            onChange={(e) => {
              const inv = invoices.find((i) => i.id === e.target.value);
              setClaimForm({
                ...claimForm,
                invoice: e.target.value,
                policy: "",
                claimed_amount: inv ? String(inv.total_amount) : claimForm.claimed_amount,
              });
            }}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Patient Invoice...</option>
            {invoices.map((inv) => (
              <option key={inv.id} value={inv.id}>
                {inv.invoice_number} — {inv.patient_display || inv.patient} (${inv.total_amount})
              </option>
            ))}
          </select>
          <select
            required
            value={claimForm.policy}
            onChange={(e) => setClaimForm({ ...claimForm, policy: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Matching Patient Insurance Policy...</option>
            {matchingPolicies.map((p) => (
              <option key={p.id} value={p.id}>
                {p.policy_number} — {p.provider_name} ({p.patient_display}) [{p.status}]
              </option>
            ))}
          </select>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Claimed Amount ($)</label>
            <input
              type="number"
              step="0.01"
              min="0.01"
              required
              value={claimForm.claimed_amount}
              onChange={(e) => setClaimForm({ ...claimForm, claimed_amount: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={claimForm.submit_immediately}
              onChange={(e) => setClaimForm({ ...claimForm, submit_immediately: e.target.checked })}
            />
            Submit claim immediately to payer
          </label>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setClaimModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              {claimForm.submit_immediately ? "Create & Submit Claim" : "Save Draft Claim"}
            </button>
          </div>
        </form>
      </Modal>

      {/* Adjudicate Claim Modal */}
      <Modal
        open={Boolean(adjudicateClaimObj)}
        title={`Adjudicate Claim${adjudicateClaimObj ? ` — ${adjudicateClaimObj.claim_number}` : ""}`}
        onClose={() => setAdjudicateClaimObj(null)}
      >
        {adjudicateClaimObj && (
          <form onSubmit={handleAdjudicateClaim} className="space-y-4">
            {modalError && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                {modalError}
              </div>
            )}
            <div className="rounded-lg bg-slate-50 p-3 text-xs text-slate-600">
              Invoice: <strong>{adjudicateClaimObj.invoice_number}</strong> | Claimed Amount:{" "}
              <strong className="text-slate-900">${adjudicateClaimObj.claimed_amount}</strong>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Decision</label>
              <select
                value={adjForm.decision}
                onChange={(e) => setAdjForm({ ...adjForm, decision: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {ADJUDICATION_DECISIONS.map((d) => (
                  <option key={d} value={d}>
                    {d.replace(/_/g, " ")}
                  </option>
                ))}
              </select>
            </div>
            {adjForm.decision !== "DENIED" && (
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">Approved Amount ($)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  max={Number(adjudicateClaimObj.claimed_amount)}
                  required={adjForm.decision === "PARTIALLY_APPROVED"}
                  value={adjForm.approved_amount}
                  onChange={(e) => setAdjForm({ ...adjForm, approved_amount: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            )}
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">
                Notes / Denial Reason {adjForm.decision === "DENIED" ? "(Required)" : "(Optional)"}
              </label>
              <textarea
                required={adjForm.decision === "DENIED"}
                placeholder="Enter adjudication remarks or denial reason..."
                value={adjForm.denial_reason}
                onChange={(e) => setAdjForm({ ...adjForm, denial_reason: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setAdjudicateClaimObj(null)}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
              >
                Cancel
              </button>
              <button type="submit" className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white">
                Save Adjudication
              </button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
};

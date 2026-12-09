import { api } from "./client";
import type {
  BillingSummary,
  ClaimAdjudicationPayload,
  InsuranceClaim,
  InsuranceClaimCreatePayload,
  InsurancePolicy,
  InsurancePolicyCreatePayload,
  InsuranceProvider,
  InsuranceProviderCreatePayload,
  Invoice,
  InvoiceCreatePayload,
  InvoiceLineItem,
  InvoiceLineItemInput,
  ListQueryParams,
  PaginatedResponse,
  Payment,
  RecordPaymentPayload,
  RecordPaymentResponse,
} from "../types";

export const financeApi = {
  // Billing Invoices
  listInvoices: async (params?: ListQueryParams): Promise<PaginatedResponse<Invoice>> => {
    const res = await api.get<PaginatedResponse<Invoice>>("/billing/invoices/", { params });
    return res.data;
  },
  getInvoice: async (id: string): Promise<Invoice> => {
    const res = await api.get<Invoice>(`/billing/invoices/${id}/`);
    return res.data;
  },
  createInvoice: async (payload: InvoiceCreatePayload): Promise<Invoice> => {
    const res = await api.post<Invoice>("/billing/invoices/", payload);
    return res.data;
  },
  updateInvoice: async (
    id: string,
    payload: Partial<InvoiceCreatePayload>
  ): Promise<Invoice> => {
    const res = await api.patch<Invoice>(`/billing/invoices/${id}/`, payload);
    return res.data;
  },
  deleteInvoice: async (id: string): Promise<void> => {
    await api.delete(`/billing/invoices/${id}/`);
  },
  issueInvoice: async (id: string): Promise<Invoice> => {
    const res = await api.post<Invoice>(`/billing/invoices/${id}/issue/`);
    return res.data;
  },
  recordPayment: async (
    invoiceId: string,
    payload: RecordPaymentPayload
  ): Promise<RecordPaymentResponse> => {
    const res = await api.post<RecordPaymentResponse>(
      `/billing/invoices/${invoiceId}/record_payment/`,
      payload
    );
    return res.data;
  },
  getBillingSummary: async (): Promise<BillingSummary> => {
    const res = await api.get<BillingSummary>("/billing/invoices/summary/");
    return res.data;
  },

  // Invoice Line Items
  listLineItems: async (params?: ListQueryParams): Promise<PaginatedResponse<InvoiceLineItem>> => {
    const res = await api.get<PaginatedResponse<InvoiceLineItem>>("/billing/line-items/", {
      params,
    });
    return res.data;
  },
  createLineItem: async (
    payload: InvoiceLineItemInput & { invoice: string }
  ): Promise<InvoiceLineItem> => {
    const res = await api.post<InvoiceLineItem>("/billing/line-items/", payload);
    return res.data;
  },
  updateLineItem: async (
    id: string,
    payload: Partial<InvoiceLineItemInput>
  ): Promise<InvoiceLineItem> => {
    const res = await api.patch<InvoiceLineItem>(`/billing/line-items/${id}/`, payload);
    return res.data;
  },
  deleteLineItem: async (id: string): Promise<void> => {
    await api.delete(`/billing/line-items/${id}/`);
  },

  // Payments
  listPayments: async (params?: ListQueryParams): Promise<PaginatedResponse<Payment>> => {
    const res = await api.get<PaginatedResponse<Payment>>("/billing/payments/", { params });
    return res.data;
  },

  // Insurance Providers
  listProviders: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<InsuranceProvider>> => {
    const res = await api.get<PaginatedResponse<InsuranceProvider>>("/insurance/providers/", {
      params,
    });
    return res.data;
  },
  createProvider: async (payload: InsuranceProviderCreatePayload): Promise<InsuranceProvider> => {
    const res = await api.post<InsuranceProvider>("/insurance/providers/", payload);
    return res.data;
  },
  updateProvider: async (
    id: string,
    payload: Partial<InsuranceProviderCreatePayload>
  ): Promise<InsuranceProvider> => {
    const res = await api.patch<InsuranceProvider>(`/insurance/providers/${id}/`, payload);
    return res.data;
  },
  deleteProvider: async (id: string): Promise<void> => {
    await api.delete(`/insurance/providers/${id}/`);
  },

  // Insurance Policies
  listPolicies: async (params?: ListQueryParams): Promise<PaginatedResponse<InsurancePolicy>> => {
    const res = await api.get<PaginatedResponse<InsurancePolicy>>("/insurance/policies/", {
      params,
    });
    return res.data;
  },
  createPolicy: async (payload: InsurancePolicyCreatePayload): Promise<InsurancePolicy> => {
    const res = await api.post<InsurancePolicy>("/insurance/policies/", payload);
    return res.data;
  },
  updatePolicy: async (
    id: string,
    payload: Partial<InsurancePolicyCreatePayload>
  ): Promise<InsurancePolicy> => {
    const res = await api.patch<InsurancePolicy>(`/insurance/policies/${id}/`, payload);
    return res.data;
  },
  deletePolicy: async (id: string): Promise<void> => {
    await api.delete(`/insurance/policies/${id}/`);
  },

  // Insurance Claims
  listClaims: async (params?: ListQueryParams): Promise<PaginatedResponse<InsuranceClaim>> => {
    const res = await api.get<PaginatedResponse<InsuranceClaim>>("/insurance/claims/", { params });
    return res.data;
  },
  getClaim: async (id: string): Promise<InsuranceClaim> => {
    const res = await api.get<InsuranceClaim>(`/insurance/claims/${id}/`);
    return res.data;
  },
  createClaim: async (payload: InsuranceClaimCreatePayload): Promise<InsuranceClaim> => {
    const res = await api.post<InsuranceClaim>("/insurance/claims/", payload);
    return res.data;
  },
  updateClaim: async (
    id: string,
    payload: Partial<InsuranceClaimCreatePayload>
  ): Promise<InsuranceClaim> => {
    const res = await api.patch<InsuranceClaim>(`/insurance/claims/${id}/`, payload);
    return res.data;
  },
  submitClaim: async (id: string): Promise<InsuranceClaim> => {
    const res = await api.post<InsuranceClaim>(`/insurance/claims/${id}/submit/`);
    return res.data;
  },
  adjudicateClaim: async (
    id: string,
    payload: ClaimAdjudicationPayload
  ): Promise<InsuranceClaim> => {
    const res = await api.post<InsuranceClaim>(`/insurance/claims/${id}/adjudicate/`, payload);
    return res.data;
  },
};

// ---------------------------------------------------------------------------
// Billing & Payments
// ---------------------------------------------------------------------------

export interface InvoiceLineItem {
  id: string;
  hospital: string;
  invoice: string;
  service_type: string;
  description: string;
  quantity: string | number;
  unit_price: string | number;
  line_total: string | number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface InvoiceLineItemInput {
  service_type: string;
  description: string;
  quantity?: string | number;
  unit_price: string | number;
}

export interface Invoice {
  id: string;
  hospital: string;
  invoice_number: string;
  patient: string;
  patient_display: string;
  encounter_type: string;
  encounter_ref: string;
  subtotal: string | number;
  discount_amount: string | number;
  tax_amount: string | number;
  total_amount: string | number;
  paid_amount: string | number;
  balance_due: string | number;
  status: "DRAFT" | "ISSUED" | "PARTIALLY_PAID" | "PAID" | "OVERDUE" | "CANCELLED" | "REFUNDED" | string;
  due_date: string | null;
  notes: string;
  line_items: InvoiceLineItem[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface InvoiceCreatePayload {
  patient: string;
  encounter_type?: string;
  encounter_ref?: string;
  discount_amount?: string | number;
  tax_amount?: string | number;
  due_date?: string | null;
  notes?: string;
  items?: InvoiceLineItemInput[];
}

export interface Payment {
  id: string;
  hospital: string;
  payment_number: string;
  invoice: string;
  invoice_number?: string;
  patient: string;
  patient_display: string;
  amount: string | number;
  payment_method: "CASH" | "CARD" | "BANK_TRANSFER" | "INSURANCE" | "MOBILE_WALLET" | string;
  transaction_ref: string;
  received_by: string | null;
  received_by_name: string;
  paid_at: string;
  status: "COMPLETED" | "PENDING" | "FAILED" | "REFUNDED" | string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface RecordPaymentPayload {
  amount: string | number;
  payment_method?: string;
  transaction_ref?: string;
  paid_at?: string;
}

export interface RecordPaymentResponse {
  invoice: Invoice;
  payment: Payment;
}

export interface BillingSummary {
  total_invoices: number;
  total_billed: string;
  total_revenue: string;
  total_receivables: string;
  overdue_count: number;
  overdue_amount: string;
  by_status: Record<
    string,
    {
      count: number;
      total_amount: string;
      paid_amount: string;
    }
  >;
}

// ---------------------------------------------------------------------------
// Insurance
// ---------------------------------------------------------------------------

export interface InsuranceProvider {
  id: string;
  hospital: string;
  code: string;
  name: string;
  contact_email: string;
  contact_phone: string;
  payer_type: string;
  claim_portal_url: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface InsuranceProviderCreatePayload {
  code: string;
  name: string;
  contact_email?: string;
  contact_phone?: string;
  payer_type: string;
  claim_portal_url?: string;
}

export interface InsurancePolicy {
  id: string;
  hospital: string;
  patient: string;
  patient_display: string;
  provider: string;
  provider_name?: string;
  policy_number: string;
  group_number: string;
  coverage_limit: string | number;
  deductible: string | number;
  valid_from: string;
  valid_to: string;
  status: "ACTIVE" | "EXPIRED" | "SUSPENDED" | "CANCELLED" | string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface InsurancePolicyCreatePayload {
  patient: string;
  provider: string;
  policy_number: string;
  group_number?: string;
  coverage_limit: string | number;
  deductible?: string | number;
  valid_from: string;
  valid_to: string;
  status?: string;
}

export interface InsuranceClaim {
  id: string;
  hospital: string;
  claim_number: string;
  policy: string;
  policy_number?: string;
  provider_name?: string;
  invoice: string;
  invoice_number?: string;
  claimed_amount: string | number;
  approved_amount: string | number | null;
  status: "DRAFT" | "SUBMITTED" | "UNDER_REVIEW" | "APPROVED" | "PARTIALLY_APPROVED" | "DENIED" | "SETTLED" | string;
  submitted_at: string | null;
  adjudicated_at: string | null;
  denial_reason: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface InsuranceClaimCreatePayload {
  policy: string;
  invoice: string;
  claimed_amount: string | number;
}

export type AdjudicationDecision = "UNDER_REVIEW" | "APPROVED" | "PARTIALLY_APPROVED" | "DENIED" | "SETTLED";

export interface ClaimAdjudicationPayload {
  decision: AdjudicationDecision;
  approved_amount?: string | number | null;
  denial_reason?: string;
}

// ---------------------------------------------------------------------------
// Inventory & Procurement
// ---------------------------------------------------------------------------

export interface Supplier {
  id: string;
  hospital: string;
  code: string;
  name: string;
  contact_person: string;
  email: string;
  phone: string;
  address: string;
  tax_id: string;
  rating: string | number | null;
  payment_terms: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface SupplierCreatePayload {
  code: string;
  name: string;
  contact_person?: string;
  email?: string;
  phone?: string;
  address?: string;
  tax_id?: string;
  rating?: string | number | null;
  payment_terms?: string;
}

export interface InventoryItem {
  id: string;
  hospital: string;
  sku: string;
  name: string;
  category: string;
  unit: string;
  current_stock: string | number;
  reorder_level: string | number;
  unit_cost: string | number;
  location: string;
  is_low_stock: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface InventoryItemCreatePayload {
  sku: string;
  name: string;
  category: string;
  unit: string;
  current_stock?: string | number;
  reorder_level: string | number;
  unit_cost: string | number;
  location?: string;
}

export interface PurchaseOrderItem {
  id: string;
  hospital: string;
  purchase_order: string;
  item: string;
  item_sku?: string;
  item_name?: string;
  quantity_ordered: string | number;
  quantity_received: string | number;
  unit_cost: string | number;
  line_total: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PurchaseOrderItemInput {
  item: string;
  quantity_ordered: string | number;
  unit_cost: string | number;
}

export interface PurchaseOrder {
  id: string;
  hospital: string;
  po_number: string;
  supplier: string;
  supplier_name?: string;
  created_by: string | null;
  created_by_name: string;
  approved_by: string | null;
  approved_by_name: string;
  status: "DRAFT" | "SUBMITTED" | "APPROVED" | "PARTIALLY_RECEIVED" | "RECEIVED" | "CANCELLED" | string;
  expected_delivery_date: string | null;
  total_amount: string | number;
  items: PurchaseOrderItem[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PurchaseOrderCreatePayload {
  supplier: string;
  expected_delivery_date?: string | null;
  order_items?: PurchaseOrderItemInput[];
}

export interface ReceiveGoodsItemInput {
  po_item_id?: string;
  item_id?: string;
  quantity_received: string | number;
}

export interface ReceiveGoodsPayload {
  items?: ReceiveGoodsItemInput[];
  notes?: string;
}

export interface StockTransaction {
  id: string;
  hospital: string;
  item: string;
  item_sku?: string;
  item_name?: string;
  transaction_type: "IN" | "OUT" | "ADJUSTMENT" | string;
  quantity: string | number;
  reference_number: string;
  performed_by: string | null;
  performed_by_name: string;
  notes: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface StockTransactionCreatePayload {
  item: string;
  transaction_type: "IN" | "OUT" | "ADJUSTMENT" | string;
  quantity: string | number;
  reference_number?: string;
  notes?: string;
}

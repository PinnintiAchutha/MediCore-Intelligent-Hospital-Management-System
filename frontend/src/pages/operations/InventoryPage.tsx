import React, { useEffect, useState } from "react";
import { AlertTriangle, ArrowLeftRight, Building, PackagePlus, Plus, ShoppingCart, Trash2 } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { StatusBadge } from "../../components/StatusBadge";

interface InventoryItem {
  id: string;
  sku: string;
  name: string;
  category: string;
  unit: string;
  current_stock: string | number;
  reorder_level: string | number;
  unit_cost: string | number;
  location?: string;
  is_low_stock?: boolean;
}

interface PurchaseOrder {
  id: string;
  po_number: string;
  supplier: string;
  supplier_name?: string;
  expected_delivery_date?: string | null;
  total_amount: string | number;
  status: string;
}

interface Supplier {
  id: string;
  code: string;
  name: string;
  contact_person: string;
  email?: string;
  phone: string;
  rating: string | number;
  payment_terms?: string;
}

interface StockTransaction {
  id: string;
  item_sku?: string;
  item_name?: string;
  transaction_type: string;
  quantity: string | number;
  reference_number: string;
  performed_by_name?: string;
  notes?: string;
  created_at: string;
}

interface PoLineDraft {
  item: string;
  quantity_ordered: string;
  unit_cost: string;
}

const ITEM_CATEGORIES = ["CONSUMABLE", "EQUIPMENT", "SURGICAL", "LINEN", "IT", "GENERAL"] as const;
const PO_STATUSES = ["DRAFT", "SUBMITTED", "APPROVED", "RECEIVED", "CANCELLED"] as const;
const TX_TYPES = ["IN", "OUT", "ADJUSTMENT"] as const;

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

const emptyPoLine = (): PoLineDraft => ({
  item: "",
  quantity_ordered: "10",
  unit_cost: "15.00",
});

export const InventoryPage: React.FC = () => {
  const [tab, setTab] = useState<"items" | "pos" | "suppliers" | "transactions">("items");
  const [items, setItems] = useState<InventoryItem[]>([]);
  const [pos, setPos] = useState<PurchaseOrder[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [transactions, setTransactions] = useState<StockTransaction[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalError, setModalError] = useState<string | null>(null);

  // Search & filters
  const [itemSearch, setItemSearch] = useState("");
  const [itemCategoryFilter, setItemCategoryFilter] = useState("");
  const [lowStockOnly, setLowStockOnly] = useState(false);
  const [poSearch, setPoSearch] = useState("");
  const [poStatusFilter, setPoStatusFilter] = useState("");
  const [supSearch, setSupSearch] = useState("");
  const [txSearch, setTxSearch] = useState("");
  const [txTypeFilter, setTxTypeFilter] = useState("");

  // Modals
  const [supplierModalOpen, setSupplierModalOpen] = useState(false);
  const [itemModalOpen, setItemModalOpen] = useState(false);
  const [poModalOpen, setPoModalOpen] = useState(false);
  const [txModalOpen, setTxModalOpen] = useState(false);

  const [supplierForm, setSupplierForm] = useState({
    code: "",
    name: "",
    contact_person: "",
    email: "",
    phone: "",
    address: "",
    tax_id: "",
    rating: "5.00",
    payment_terms: "NET_30",
  });

  const [itemForm, setItemForm] = useState({
    sku: "",
    name: "",
    category: "CONSUMABLE",
    unit: "UNIT",
    current_stock: "0",
    reorder_level: "10",
    unit_cost: "10.00",
    location: "",
  });

  const [poForm, setPoForm] = useState({
    supplier: "",
    expected_delivery_date: new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 10),
    status: "SUBMITTED",
  });
  const [poLines, setPoLines] = useState<PoLineDraft[]>([emptyPoLine()]);

  const [txForm, setTxForm] = useState({
    item: "",
    transaction_type: "IN",
    quantity: "10",
    reference_number: "",
    notes: "",
  });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const itemParams: Record<string, string> = {};
      if (itemSearch) itemParams.search = itemSearch;
      if (itemCategoryFilter) itemParams.category = itemCategoryFilter;

      const poParams: Record<string, string> = {};
      if (poSearch) poParams.search = poSearch;
      if (poStatusFilter) poParams.status = poStatusFilter;

      const txParams: Record<string, string> = {};
      if (txSearch) txParams.search = txSearch;
      if (txTypeFilter) txParams.transaction_type = txTypeFilter;

      const itemsEndpoint = lowStockOnly ? "/inventory/items/low_stock/" : "/inventory/items/";

      const [i, p, s, tx] = await Promise.all([
        api.get(itemsEndpoint, { params: itemParams }),
        api.get("/inventory/purchase-orders/", { params: poParams }),
        api.get("/inventory/suppliers/", { params: supSearch ? { search: supSearch } : {} }),
        api.get("/inventory/transactions/", { params: txParams }),
      ]);
      setItems(i.data.results ?? (Array.isArray(i.data) ? i.data : []));
      setPos(p.data.results ?? []);
      setSuppliers(s.data.results ?? []);
      setTransactions(tx.data.results ?? []);
    } catch {
      setError("Failed to load inventory data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [
    itemSearch,
    itemCategoryFilter,
    lowStockOnly,
    poSearch,
    poStatusFilter,
    supSearch,
    txSearch,
    txTypeFilter,
  ]);

  const poAction = async (id: string, action: string) => {
    setError(null);
    try {
      await api.post(`/inventory/purchase-orders/${id}/${action}/`, {});
      loadData();
    } catch (err: unknown) {
      setError(extractError(err, `Failed to ${action} purchase order.`));
    }
  };

  const handleAddSupplier = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await api.post("/inventory/suppliers/", {
        ...supplierForm,
        rating: Number(supplierForm.rating),
      });
      setSupplierModalOpen(false);
      setSupplierForm({
        code: "",
        name: "",
        contact_person: "",
        email: "",
        phone: "",
        address: "",
        tax_id: "",
        rating: "5.00",
        payment_terms: "NET_30",
      });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to add supplier."));
    }
  };

  const handleAddItem = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await api.post("/inventory/items/", {
        ...itemForm,
        current_stock: Number(itemForm.current_stock),
        reorder_level: Number(itemForm.reorder_level),
        unit_cost: Number(itemForm.unit_cost),
      });
      setItemModalOpen(false);
      setItemForm({
        sku: "",
        name: "",
        category: "CONSUMABLE",
        unit: "UNIT",
        current_stock: "0",
        reorder_level: "10",
        unit_cost: "10.00",
        location: "",
      });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to add inventory item."));
    }
  };

  const handleCreatePo = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    const validLines = poLines.filter((l) => l.item);
    if (validLines.length === 0) {
      setModalError("Add at least one item to the purchase order.");
      return;
    }
    try {
      await api.post("/inventory/purchase-orders/", {
        supplier: poForm.supplier,
        expected_delivery_date: poForm.expected_delivery_date || null,
        status: poForm.status,
        order_items: validLines.map((l) => ({
          item: l.item,
          quantity_ordered: Number(l.quantity_ordered),
          unit_cost: Number(l.unit_cost),
        })),
      });
      setPoModalOpen(false);
      setPoForm({
        supplier: "",
        expected_delivery_date: new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 10),
        status: "SUBMITTED",
      });
      setPoLines([emptyPoLine()]);
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to create purchase order."));
    }
  };

  const handleLogTransaction = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await api.post("/inventory/transactions/", {
        ...txForm,
        quantity: Number(txForm.quantity),
      });
      setTxModalOpen(false);
      setTxForm({
        item: "",
        transaction_type: "IN",
        quantity: "10",
        reference_number: "",
        notes: "",
      });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to record stock transaction."));
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {(
            [
              ["items", "Inventory Stock"],
              ["pos", "Purchase Orders"],
              ["suppliers", "Suppliers"],
              ["transactions", "Stock Transactions"],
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
              setItemModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3 py-2 text-xs font-semibold text-white hover:bg-medicore-700"
          >
            <PackagePlus className="h-4 w-4" /> Add Inventory Item
          </button>
          <button
            type="button"
            onClick={() => {
              setModalError(null);
              setPoModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <ShoppingCart className="h-4 w-4" /> Create Purchase Order
          </button>
          <button
            type="button"
            onClick={() => {
              setModalError(null);
              setSupplierModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Building className="h-4 w-4" /> Add Supplier
          </button>
        </div>
      </div>

      {tab === "items" && (
        <DataTable
          title="Hospital Inventory & Supplies"
          loading={loading}
          error={error}
          data={items}
          search={itemSearch}
          onSearchChange={setItemSearch}
          actions={
            <div className="flex flex-wrap items-center gap-2">
              <select
                value={itemCategoryFilter}
                onChange={(e) => setItemCategoryFilter(e.target.value)}
                className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
              >
                <option value="">All Categories</option>
                {ITEM_CATEGORIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={() => setLowStockOnly((v) => !v)}
                className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold ${
                  lowStockOnly
                    ? "border-amber-500 bg-amber-50 text-amber-800"
                    : "border-slate-300 bg-white text-slate-700"
                }`}
              >
                <AlertTriangle className="h-3.5 w-3.5" /> Low Stock Only
              </button>
            </div>
          }
          columns={[
            { key: "sku", header: "SKU" },
            { key: "name", header: "Item" },
            { key: "category", header: "Category" },
            { key: "unit", header: "Unit" },
            {
              key: "current_stock",
              header: "Stock",
              render: (r) => (
                <span className={r.is_low_stock ? "font-semibold text-amber-700" : "text-slate-800"}>
                  {r.current_stock}
                </span>
              ),
            },
            { key: "reorder_level", header: "Reorder Level" },
            { key: "unit_cost", header: "Unit Cost ($)" },
            { key: "location", header: "Location" },
          ]}
        />
      )}

      {tab === "pos" && (
        <DataTable
          title="Procurement Purchase Orders"
          loading={loading}
          error={error}
          data={pos}
          search={poSearch}
          onSearchChange={setPoSearch}
          actions={
            <select
              value={poStatusFilter}
              onChange={(e) => setPoStatusFilter(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="">All Statuses</option>
              {PO_STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          }
          columns={[
            { key: "po_number", header: "PO #" },
            { key: "supplier_name", header: "Supplier" },
            { key: "expected_delivery_date", header: "Expected Delivery" },
            { key: "total_amount", header: "Amount ($)" },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
            {
              key: "actions",
              header: "Workflow",
              render: (r) => (
                <div className="flex flex-wrap gap-1.5">
                  {r.status === "DRAFT" && (
                    <button
                      type="button"
                      onClick={() => poAction(String(r.id), "submit")}
                      className="rounded bg-indigo-600 px-2.5 py-1 text-xs font-semibold text-white"
                    >
                      Submit
                    </button>
                  )}
                  {(r.status === "DRAFT" || r.status === "SUBMITTED") && (
                    <button
                      type="button"
                      onClick={() => poAction(String(r.id), "approve")}
                      className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white"
                    >
                      Approve
                    </button>
                  )}
                  {r.status === "APPROVED" && (
                    <button
                      type="button"
                      onClick={() => poAction(String(r.id), "receive_goods")}
                      className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white"
                    >
                      Receive Goods
                    </button>
                  )}
                </div>
              ),
            },
          ]}
        />
      )}

      {tab === "suppliers" && (
        <DataTable
          title="Approved Medical Suppliers"
          loading={loading}
          error={error}
          data={suppliers}
          search={supSearch}
          onSearchChange={setSupSearch}
          columns={[
            { key: "code", header: "Code" },
            { key: "name", header: "Supplier" },
            { key: "contact_person", header: "Contact" },
            { key: "email", header: "Email" },
            { key: "phone", header: "Phone" },
            { key: "payment_terms", header: "Terms" },
            { key: "rating", header: "Rating" },
          ]}
        />
      )}

      {tab === "transactions" && (
        <DataTable
          title="Stock Movements & Audit Ledger"
          loading={loading}
          error={error}
          data={transactions}
          search={txSearch}
          onSearchChange={setTxSearch}
          actions={
            <div className="flex flex-wrap items-center gap-2">
              <select
                value={txTypeFilter}
                onChange={(e) => setTxTypeFilter(e.target.value)}
                className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
              >
                <option value="">All Types</option>
                {TX_TYPES.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={() => {
                  setModalError(null);
                  setTxModalOpen(true);
                }}
                className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3 py-1.5 text-xs font-semibold text-white"
              >
                <ArrowLeftRight className="h-3.5 w-3.5" /> Record Transaction
              </button>
            </div>
          }
          columns={[
            {
              key: "created_at",
              header: "Timestamp",
              render: (r) => new Date(r.created_at).toLocaleString(),
            },
            { key: "item_sku", header: "SKU" },
            { key: "item_name", header: "Item" },
            {
              key: "transaction_type",
              header: "Type",
              render: (r) => <StatusBadge status={r.transaction_type === "IN" ? "ACTIVE" : r.transaction_type === "OUT" ? "HIGH" : "PENDING"} />,
            },
            { key: "quantity", header: "Quantity" },
            { key: "reference_number", header: "Reference #" },
            { key: "performed_by_name", header: "Performed By" },
            { key: "notes", header: "Notes" },
          ]}
        />
      )}

      {/* Add Supplier Modal */}
      <Modal open={supplierModalOpen} title="Add Medical Supplier" onClose={() => setSupplierModalOpen(false)}>
        <form onSubmit={handleAddSupplier} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 sm:col-span-2">
              {modalError}
            </div>
          )}
          <input
            required
            placeholder="Supplier Code (e.g. SUP-001)"
            value={supplierForm.code}
            onChange={(e) => setSupplierForm({ ...supplierForm, code: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            required
            placeholder="Supplier Name"
            value={supplierForm.name}
            onChange={(e) => setSupplierForm({ ...supplierForm, name: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            placeholder="Contact Person"
            value={supplierForm.contact_person}
            onChange={(e) => setSupplierForm({ ...supplierForm, contact_person: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            placeholder="Phone"
            value={supplierForm.phone}
            onChange={(e) => setSupplierForm({ ...supplierForm, phone: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="email"
            placeholder="Email"
            value={supplierForm.email}
            onChange={(e) => setSupplierForm({ ...supplierForm, email: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            placeholder="Tax ID"
            value={supplierForm.tax_id}
            onChange={(e) => setSupplierForm({ ...supplierForm, tax_id: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            placeholder="Payment Terms (e.g. NET_30)"
            value={supplierForm.payment_terms}
            onChange={(e) => setSupplierForm({ ...supplierForm, payment_terms: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="number"
            step="0.1"
            min="0"
            max="5"
            placeholder="Rating (0-5)"
            value={supplierForm.rating}
            onChange={(e) => setSupplierForm({ ...supplierForm, rating: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <textarea
            placeholder="Address"
            value={supplierForm.address}
            onChange={(e) => setSupplierForm({ ...supplierForm, address: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:col-span-2"
          />
          <div className="flex justify-end gap-2 sm:col-span-2">
            <button
              type="button"
              onClick={() => setSupplierModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Save Supplier
            </button>
          </div>
        </form>
      </Modal>

      {/* Add Inventory Item Modal */}
      <Modal open={itemModalOpen} title="Add Inventory Item" onClose={() => setItemModalOpen(false)}>
        <form onSubmit={handleAddItem} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 sm:col-span-2">
              {modalError}
            </div>
          )}
          <input
            required
            placeholder="SKU (e.g. INV-GLV-M)"
            value={itemForm.sku}
            onChange={(e) => setItemForm({ ...itemForm, sku: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            required
            placeholder="Item Name"
            value={itemForm.name}
            onChange={(e) => setItemForm({ ...itemForm, name: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <select
            value={itemForm.category}
            onChange={(e) => setItemForm({ ...itemForm, category: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {ITEM_CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <input
            required
            placeholder="Unit (e.g. BOX, UNIT, PACK)"
            value={itemForm.unit}
            onChange={(e) => setItemForm({ ...itemForm, unit: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Opening Stock</label>
            <input
              type="number"
              step="0.01"
              min="0"
              required
              value={itemForm.current_stock}
              onChange={(e) => setItemForm({ ...itemForm, current_stock: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Reorder Level</label>
            <input
              type="number"
              step="0.01"
              min="0"
              required
              value={itemForm.reorder_level}
              onChange={(e) => setItemForm({ ...itemForm, reorder_level: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Unit Cost ($)</label>
            <input
              type="number"
              step="0.01"
              min="0"
              required
              value={itemForm.unit_cost}
              onChange={(e) => setItemForm({ ...itemForm, unit_cost: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Storage Location</label>
            <input
              placeholder="e.g. Central Store Rack B2"
              value={itemForm.location}
              onChange={(e) => setItemForm({ ...itemForm, location: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2 sm:col-span-2">
            <button
              type="button"
              onClick={() => setItemModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Save Item
            </button>
          </div>
        </form>
      </Modal>

      {/* Create Purchase Order Modal */}
      <Modal open={poModalOpen} title="Create Purchase Order" onClose={() => setPoModalOpen(false)}>
        <form onSubmit={handleCreatePo} className="space-y-4">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {modalError}
            </div>
          )}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <select
              required
              value={poForm.supplier}
              onChange={(e) => setPoForm({ ...poForm, supplier: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:col-span-2"
            >
              <option value="">Select Supplier...</option>
              {suppliers.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.code} — {s.name}
                </option>
              ))}
            </select>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Expected Delivery</label>
              <input
                type="date"
                value={poForm.expected_delivery_date}
                onChange={(e) => setPoForm({ ...poForm, expected_delivery_date: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Initial Status</label>
              <select
                value={poForm.status}
                onChange={(e) => setPoForm({ ...poForm, status: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="SUBMITTED">Submitted</option>
                <option value="DRAFT">Draft</option>
              </select>
            </div>
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-600">Order Items</span>
              <button
                type="button"
                onClick={() => setPoLines((prev) => [...prev, emptyPoLine()])}
                className="inline-flex items-center gap-1 rounded border border-medicore-300 bg-medicore-50 px-2.5 py-1 text-xs font-semibold text-medicore-700"
              >
                <Plus className="h-3.5 w-3.5" /> Add Line
              </button>
            </div>
            {poLines.map((line, idx) => (
              <div key={idx} className="grid grid-cols-12 items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 p-2">
                <select
                  required
                  value={line.item}
                  onChange={(e) => {
                    const selected = items.find((it) => it.id === e.target.value);
                    setPoLines((prev) =>
                      prev.map((x, i) =>
                        i === idx
                          ? {
                              ...x,
                              item: e.target.value,
                              unit_cost: selected ? String(selected.unit_cost) : x.unit_cost,
                            }
                          : x
                      )
                    );
                  }}
                  className="col-span-6 rounded border border-slate-300 bg-white px-2 py-1.5 text-xs"
                >
                  <option value="">Select Item...</option>
                  {items.map((it) => (
                    <option key={it.id} value={it.id}>
                      {it.sku} — {it.name}
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  min="0.01"
                  step="0.01"
                  required
                  placeholder="Qty"
                  value={line.quantity_ordered}
                  onChange={(e) =>
                    setPoLines((prev) =>
                      prev.map((x, i) => (i === idx ? { ...x, quantity_ordered: e.target.value } : x))
                    )
                  }
                  className="col-span-2 rounded border border-slate-300 bg-white px-2 py-1.5 text-xs"
                />
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  required
                  placeholder="Unit Cost"
                  value={line.unit_cost}
                  onChange={(e) =>
                    setPoLines((prev) =>
                      prev.map((x, i) => (i === idx ? { ...x, unit_cost: e.target.value } : x))
                    )
                  }
                  className="col-span-3 rounded border border-slate-300 bg-white px-2 py-1.5 text-xs"
                />
                <div className="col-span-1 flex justify-end">
                  {poLines.length > 1 && (
                    <button
                      type="button"
                      onClick={() => setPoLines((prev) => prev.filter((_, i) => i !== idx))}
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

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setPoModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Create Purchase Order
            </button>
          </div>
        </form>
      </Modal>

      {/* Log Stock Transaction Modal */}
      <Modal open={txModalOpen} title="Record Stock Movement" onClose={() => setTxModalOpen(false)}>
        <form onSubmit={handleLogTransaction} className="space-y-4">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {modalError}
            </div>
          )}
          <select
            required
            value={txForm.item}
            onChange={(e) => setTxForm({ ...txForm, item: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Inventory Item...</option>
            {items.map((it) => (
              <option key={it.id} value={it.id}>
                {it.sku} — {it.name} (Stock: {it.current_stock})
              </option>
            ))}
          </select>
          <div className="grid grid-cols-2 gap-3">
            <select
              value={txForm.transaction_type}
              onChange={(e) => setTxForm({ ...txForm, transaction_type: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {TX_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
            <input
              type="number"
              step="0.01"
              required
              placeholder="Quantity"
              value={txForm.quantity}
              onChange={(e) => setTxForm({ ...txForm, quantity: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <input
            placeholder="Reference Number (optional)"
            value={txForm.reference_number}
            onChange={(e) => setTxForm({ ...txForm, reference_number: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <textarea
            placeholder="Notes"
            value={txForm.notes}
            onChange={(e) => setTxForm({ ...txForm, notes: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setTxModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Submit Transaction
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

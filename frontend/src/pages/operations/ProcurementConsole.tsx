import React, { useEffect, useState } from "react";
import { PackageCheck, Plus, Truck } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { PageHeader } from "../../components/PageHeader";
import { StatCard } from "../../components/StatCard";
import { StatusBadge } from "../../components/StatusBadge";
import { Tabs } from "../../components/Tabs";
import { formatCurrency } from "../../utils/formatters";

export const ProcurementConsole: React.FC = () => {
  const [tab, setTab] = useState<"pos" | "transactions" | "lowstock">("pos");
  const [pos, setPos] = useState<Array<Record<string, unknown>>>([]);
  const [txns, setTxns] = useState<Array<Record<string, unknown>>>([]);
  const [lowStock, setLowStock] = useState<Array<Record<string, unknown>>>([]);
  const [suppliers, setSuppliers] = useState<Array<Record<string, unknown>>>([]);
  const [items, setItems] = useState<Array<Record<string, unknown>>>([]);
  const [loading, setLoading] = useState(true);
  const [poModal, setPoModal] = useState(false);
  const [poForm, setPoForm] = useState({ supplier: "", item: "", quantity_ordered: "25", unit_cost: "150" });

  const loadAll = async () => {
    setLoading(true);
    try {
      const [p, t, l, s, i] = await Promise.all([
        api.get("/inventory/purchase-orders/"),
        api.get("/inventory/transactions/"),
        api.get("/inventory/items/low_stock/"),
        api.get("/inventory/suppliers/?page_size=50"),
        api.get("/inventory/items/?page_size=50"),
      ]);
      setPos(p.data.results ?? []);
      setTxns(t.data.results ?? []);
      setLowStock(Array.isArray(l.data) ? l.data : l.data.results ?? []);
      setSuppliers(s.data.results ?? []);
      setItems(i.data.results ?? []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const poAction = async (id: string, action: string) => {
    await api.post(`/inventory/purchase-orders/${id}/${action}/`, {});
    loadAll();
  };

  const createPo = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/inventory/purchase-orders/", {
      supplier: poForm.supplier,
      order_items: [
        {
          item: poForm.item,
          quantity_ordered: Number(poForm.quantity_ordered),
          unit_cost: Number(poForm.unit_cost),
        },
      ],
    });
    setPoModal(false);
    loadAll();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Supply Chain, Procurement & Stock Ledger"
        subtitle="Manage supplier purchase orders, goods receipt, and real-time stock movements"
        actions={
          <button type="button" onClick={() => setPoModal(true)} className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3.5 py-2 text-xs font-semibold text-white">
            <Plus className="h-4 w-4" /> New Purchase Order
          </button>
        }
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard title="Active Purchase Orders" value={pos.length} accent="blue" icon={<Truck className="h-5 w-5" />} />
        <StatCard title="Stock Transactions" value={txns.length} accent="teal" icon={<PackageCheck className="h-5 w-5" />} />
        <StatCard title="Low Stock Alerts" value={lowStock.length} accent="rose" />
      </div>

      <Tabs
        activeKey={tab}
        onChange={(k) => setTab(k as "pos" | "transactions" | "lowstock")}
        tabs={[
          { key: "pos", label: "Purchase Orders", badge: pos.length },
          { key: "transactions", label: "Stock Ledger", badge: txns.length },
          { key: "lowstock", label: "Low Stock Items", badge: lowStock.length },
        ]}
      />

      {tab === "pos" && (
        <DataTable
          title="Purchase Orders"
          loading={loading}
          data={pos}
          columns={[
            { key: "po_number", header: "PO #" },
            { key: "supplier_name", header: "Supplier" },
            { key: "total_amount", header: "Total", render: (r) => formatCurrency(String(r.total_amount)) },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
            {
              key: "actions",
              header: "Workflow",
              render: (r) => (
                <div className="flex gap-1.5">
                  {r.status === "DRAFT" && (
                    <button type="button" onClick={() => poAction(String(r.id), "submit")} className="rounded bg-indigo-600 px-2.5 py-1 text-xs font-semibold text-white">
                      Submit
                    </button>
                  )}
                  {(r.status === "DRAFT" || r.status === "SUBMITTED") && (
                    <button type="button" onClick={() => poAction(String(r.id), "approve")} className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white">
                      Approve
                    </button>
                  )}
                  {r.status === "APPROVED" && (
                    <button type="button" onClick={() => poAction(String(r.id), "receive_goods")} className="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white">
                      Receive Goods
                    </button>
                  )}
                </div>
              ),
            },
          ]}
        />
      )}

      {tab === "transactions" && (
        <DataTable
          title="Stock Movement Ledger"
          loading={loading}
          data={txns}
          columns={[
            { key: "item_name", header: "Item" },
            { key: "transaction_type", header: "Type", render: (r) => <StatusBadge status={String(r.transaction_type)} /> },
            { key: "quantity", header: "Qty" },
            { key: "reference_number", header: "Reference" },
          ]}
        />
      )}

      {tab === "lowstock" && (
        <DataTable
          title="Items Below Reorder Threshold"
          loading={loading}
          data={lowStock}
          columns={[
            { key: "sku", header: "SKU" },
            { key: "name", header: "Item Name" },
            { key: "current_stock", header: "Current Stock" },
            { key: "reorder_level", header: "Reorder Level" },
          ]}
        />
      )}

      <Modal open={poModal} title="Create Purchase Order" onClose={() => setPoModal(false)}>
        <form onSubmit={createPo} className="space-y-3">
          <select required value={poForm.supplier} onChange={(e) => setPoForm({ ...poForm, supplier: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
            <option value="">Select Supplier...</option>
            {suppliers.map((s) => <option key={String(s.id)} value={String(s.id)}>{String(s.name)}</option>)}
          </select>
          <select required value={poForm.item} onChange={(e) => setPoForm({ ...poForm, item: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
            <option value="">Select Inventory Item...</option>
            {items.map((i) => <option key={String(i.id)} value={String(i.id)}>{String(i.sku)} — {String(i.name)}</option>)}
          </select>
          <div className="grid grid-cols-2 gap-3">
            <input type="number" required placeholder="Quantity" value={poForm.quantity_ordered} onChange={(e) => setPoForm({ ...poForm, quantity_ordered: e.target.value })} className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            <input type="number" step="0.01" required placeholder="Unit Cost" value={poForm.unit_cost} onChange={(e) => setPoForm({ ...poForm, unit_cost: e.target.value })} className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <div className="flex justify-end"><button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">Create PO</button></div>
        </form>
      </Modal>
    </div>
  );
};

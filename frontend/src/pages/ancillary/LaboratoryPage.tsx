import React, { useEffect, useState } from "react";
import { Download, FlaskConical, Plus } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { StatusBadge } from "../../components/StatusBadge";

interface LabResult {
  id: string;
  result_value: string;
  reference_range: string;
  unit: string;
  is_abnormal: boolean;
  interpretation: string;
}

interface LabOrder {
  id: string;
  order_number: string;
  patient_name: string;
  patient_mrn?: string;
  test: string;
  test_name: string;
  test_code?: string;
  priority: string;
  sample_barcode: string;
  status: string;
  clinical_notes?: string;
  result?: LabResult | null;
}

interface LabCatalogItem {
  id: string;
  code: string;
  name: string;
  category: string;
  sample_type: string;
  normal_range_text: string;
  unit: string;
  price: string | number;
  turnaround_hours: number;
}

interface PatientOption {
  id: string;
  mrn: string;
  first_name: string;
  last_name: string;
}

const LAB_CATEGORIES = ["HEMATOLOGY", "BIOCHEMISTRY", "MICROBIOLOGY", "PATHOLOGY", "SEROLOGY"] as const;
const ORDER_PRIORITIES = ["ROUTINE", "URGENT", "STAT"] as const;
const ORDER_STATUSES = [
  "ORDERED",
  "SAMPLE_COLLECTED",
  "IN_PROGRESS",
  "COMPLETED",
  "VERIFIED",
  "CANCELLED",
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

export const LaboratoryPage: React.FC = () => {
  const [orders, setOrders] = useState<LabOrder[]>([]);
  const [catalog, setCatalog] = useState<LabCatalogItem[]>([]);
  const [patients, setPatients] = useState<PatientOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalError, setModalError] = useState<string | null>(null);

  // Search & filters
  const [orderSearch, setOrderSearch] = useState("");
  const [orderStatusFilter, setOrderStatusFilter] = useState("");
  const [orderPriorityFilter, setOrderPriorityFilter] = useState("");
  const [catalogSearch, setCatalogSearch] = useState("");
  const [catalogCategoryFilter, setCatalogCategoryFilter] = useState("");

  // Modals
  const [orderModalOpen, setOrderModalOpen] = useState(false);
  const [catalogModalOpen, setCatalogModalOpen] = useState(false);
  const [resultModalOrder, setResultModalOrder] = useState<LabOrder | null>(null);

  const [orderForm, setOrderForm] = useState({
    patient: "",
    test: "",
    priority: "ROUTINE",
    clinical_notes: "",
  });

  const [catalogForm, setCatalogForm] = useState({
    code: "",
    name: "",
    category: "HEMATOLOGY",
    sample_type: "Blood",
    normal_range_text: "",
    unit: "mg/dL",
    price: "25.00",
    turnaround_hours: 24,
  });

  const [resultForm, setResultForm] = useState({
    result_value: "",
    reference_range: "Normal",
    unit: "mg/dL",
    is_abnormal: false,
    interpretation: "",
  });

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const orderParams: Record<string, string> = {};
      if (orderSearch) orderParams.search = orderSearch;
      if (orderStatusFilter) orderParams.status = orderStatusFilter;
      if (orderPriorityFilter) orderParams.priority = orderPriorityFilter;

      const catParams: Record<string, string> = {};
      if (catalogSearch) catParams.search = catalogSearch;
      if (catalogCategoryFilter) catParams.category = catalogCategoryFilter;

      const [o, c, pts] = await Promise.all([
        api.get("/laboratory/orders/", { params: orderParams }),
        api.get("/laboratory/catalog/", { params: catParams }),
        api.get("/patients/patients/?page_size=100").catch(() => ({ data: { results: [] } })),
      ]);
      setOrders(o.data.results ?? []);
      setCatalog(c.data.results ?? []);
      setPatients(pts.data.results ?? []);
    } catch {
      setError("Failed to load laboratory data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [orderSearch, orderStatusFilter, orderPriorityFilter, catalogSearch, catalogCategoryFilter]);

  const labAction = async (id: string, action: string) => {
    setError(null);
    try {
      await api.post(`/laboratory/orders/${id}/${action}/`, {});
      loadData();
    } catch (err: unknown) {
      setError(extractError(err, `Failed to execute ${action}.`));
    }
  };

  const downloadPdf = async (order: LabOrder) => {
    setError(null);
    try {
      const res = await api.get(`/laboratory/orders/${order.id}/download_report/`, {
        responseType: "blob",
      });
      const url = window.URL.createObjectURL(new Blob([res.data], { type: "application/pdf" }));
      const link = document.createElement("a");
      link.href = url;
      link.download = `lab_report_${order.order_number}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err: unknown) {
      setError(extractError(err, "Failed to download lab PDF report."));
    }
  };

  const openResultModal = (order: LabOrder) => {
    const matchedTest = catalog.find((t) => t.id === order.test);
    setModalError(null);
    setResultForm({
      result_value: order.result?.result_value || "",
      reference_range: order.result?.reference_range || matchedTest?.normal_range_text || "Normal",
      unit: order.result?.unit || matchedTest?.unit || "mg/dL",
      is_abnormal: order.result?.is_abnormal || false,
      interpretation: order.result?.interpretation || "",
    });
    setResultModalOrder(order);
  };

  const submitResult = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resultModalOrder) return;
    setModalError(null);
    try {
      await api.post(`/laboratory/orders/${resultModalOrder.id}/submit_result/`, resultForm);
      setResultModalOrder(null);
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to submit lab result."));
    }
  };

  const handleCreateOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await api.post("/laboratory/orders/", orderForm);
      setOrderModalOpen(false);
      setOrderForm({ patient: "", test: "", priority: "ROUTINE", clinical_notes: "" });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to create lab order."));
    }
  };

  const handleAddCatalogTest = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await api.post("/laboratory/catalog/", {
        ...catalogForm,
        price: Number(catalogForm.price),
        turnaround_hours: Number(catalogForm.turnaround_hours),
      });
      setCatalogModalOpen(false);
      setCatalogForm({
        code: "",
        name: "",
        category: "HEMATOLOGY",
        sample_type: "Blood",
        normal_range_text: "",
        unit: "mg/dL",
        price: "25.00",
        turnaround_hours: 24,
      });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to add test to catalog."));
    }
  };

  return (
    <div className="space-y-6">
      <DataTable
        title="Laboratory Orders & Report Verification"
        loading={loading}
        error={error}
        data={orders}
        search={orderSearch}
        onSearchChange={setOrderSearch}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={orderStatusFilter}
              onChange={(e) => setOrderStatusFilter(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="">All Statuses</option>
              {ORDER_STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s.replace(/_/g, " ")}
                </option>
              ))}
            </select>
            <select
              value={orderPriorityFilter}
              onChange={(e) => setOrderPriorityFilter(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="">All Priorities</option>
              {ORDER_PRIORITIES.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={() => {
                setModalError(null);
                setOrderModalOpen(true);
              }}
              className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-medicore-700"
            >
              <Plus className="h-4 w-4" /> Create Lab Order
            </button>
          </div>
        }
        columns={[
          { key: "order_number", header: "Lab #" },
          { key: "patient_name", header: "Patient" },
          { key: "test_name", header: "Test" },
          { key: "priority", header: "Priority", render: (r) => <StatusBadge status={String(r.priority)} /> },
          { key: "sample_barcode", header: "Barcode" },
          {
            key: "result",
            header: "Result",
            render: (r) =>
              r.result ? (
                <span className={r.result.is_abnormal ? "font-semibold text-rose-700" : "text-slate-700"}>
                  {r.result.result_value} {r.result.unit}
                  {r.result.is_abnormal ? " (ABN)" : ""}
                </span>
              ) : (
                "—"
              ),
          },
          { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
          {
            key: "actions",
            header: "Workflow",
            render: (r) => (
              <div className="flex flex-wrap gap-1.5">
                {r.status === "ORDERED" && (
                  <button
                    type="button"
                    onClick={() => labAction(String(r.id), "collect_sample")}
                    className="rounded bg-blue-600 px-2 py-1 text-[11px] font-semibold text-white"
                  >
                    Collect Sample
                  </button>
                )}
                {(r.status === "SAMPLE_COLLECTED" || r.status === "IN_PROGRESS") && (
                  <button
                    type="button"
                    onClick={() => openResultModal(r)}
                    className="rounded bg-indigo-600 px-2 py-1 text-[11px] font-semibold text-white"
                  >
                    Enter Result
                  </button>
                )}
                {r.status === "COMPLETED" && (
                  <button
                    type="button"
                    onClick={() => labAction(String(r.id), "verify")}
                    className="rounded bg-emerald-600 px-2 py-1 text-[11px] font-semibold text-white"
                  >
                    Verify
                  </button>
                )}
                {(r.status === "COMPLETED" || r.status === "VERIFIED") && (
                  <button
                    type="button"
                    onClick={() => downloadPdf(r)}
                    className="inline-flex items-center gap-1 rounded border border-slate-300 px-2 py-1 text-[11px] text-slate-700 hover:bg-slate-50"
                  >
                    <Download className="h-3 w-3" /> PDF
                  </button>
                )}
              </div>
            ),
          },
        ]}
      />

      <DataTable
        title="Laboratory Test Catalog"
        loading={loading}
        data={catalog}
        search={catalogSearch}
        onSearchChange={setCatalogSearch}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={catalogCategoryFilter}
              onChange={(e) => setCatalogCategoryFilter(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="">All Categories</option>
              {LAB_CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={() => {
                setModalError(null);
                setCatalogModalOpen(true);
              }}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <FlaskConical className="h-4 w-4" /> Add Lab Test
            </button>
          </div>
        }
        columns={[
          { key: "code", header: "Code" },
          { key: "name", header: "Test Name" },
          { key: "category", header: "Category" },
          { key: "sample_type", header: "Sample" },
          { key: "normal_range_text", header: "Normal Range" },
          { key: "unit", header: "Unit" },
          { key: "turnaround_hours", header: "TAT (hrs)" },
          { key: "price", header: "Fee ($)" },
        ]}
      />

      {/* Create Lab Order Modal */}
      <Modal open={orderModalOpen} title="Create Laboratory Order" onClose={() => setOrderModalOpen(false)}>
        <form onSubmit={handleCreateOrder} className="space-y-4">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {modalError}
            </div>
          )}
          <select
            required
            value={orderForm.patient}
            onChange={(e) => setOrderForm({ ...orderForm, patient: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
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
            value={orderForm.test}
            onChange={(e) => setOrderForm({ ...orderForm, test: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Lab Test from Catalog...</option>
            {catalog.map((t) => (
              <option key={t.id} value={t.id}>
                {t.code} — {t.name} (${t.price})
              </option>
            ))}
          </select>
          <select
            value={orderForm.priority}
            onChange={(e) => setOrderForm({ ...orderForm, priority: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {ORDER_PRIORITIES.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
          <textarea
            placeholder="Clinical Notes / Reason for Test"
            value={orderForm.clinical_notes}
            onChange={(e) => setOrderForm({ ...orderForm, clinical_notes: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setOrderModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Submit Lab Order
            </button>
          </div>
        </form>
      </Modal>

      {/* Add Lab Test to Catalog Modal */}
      <Modal open={catalogModalOpen} title="Add Lab Test to Catalog" onClose={() => setCatalogModalOpen(false)}>
        <form onSubmit={handleAddCatalogTest} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 sm:col-span-2">
              {modalError}
            </div>
          )}
          <input
            required
            placeholder="Test Code (e.g. CBC-01)"
            value={catalogForm.code}
            onChange={(e) => setCatalogForm({ ...catalogForm, code: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            required
            placeholder="Test Name (e.g. Complete Blood Count)"
            value={catalogForm.name}
            onChange={(e) => setCatalogForm({ ...catalogForm, name: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <select
            value={catalogForm.category}
            onChange={(e) => setCatalogForm({ ...catalogForm, category: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {LAB_CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <input
            required
            placeholder="Sample Type (e.g. Blood, Urine)"
            value={catalogForm.sample_type}
            onChange={(e) => setCatalogForm({ ...catalogForm, sample_type: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            placeholder="Normal Range (e.g. 12.0 - 16.0)"
            value={catalogForm.normal_range_text}
            onChange={(e) => setCatalogForm({ ...catalogForm, normal_range_text: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            placeholder="Unit (e.g. g/dL)"
            value={catalogForm.unit}
            onChange={(e) => setCatalogForm({ ...catalogForm, unit: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Price ($)</label>
            <input
              type="number"
              step="0.01"
              min="0"
              required
              value={catalogForm.price}
              onChange={(e) => setCatalogForm({ ...catalogForm, price: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Turnaround (hours)</label>
            <input
              type="number"
              min="1"
              required
              value={catalogForm.turnaround_hours}
              onChange={(e) => setCatalogForm({ ...catalogForm, turnaround_hours: Number(e.target.value) })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2 sm:col-span-2">
            <button
              type="button"
              onClick={() => setCatalogModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Add Test to Catalog
            </button>
          </div>
        </form>
      </Modal>

      {/* Submit Result Modal */}
      <Modal
        open={Boolean(resultModalOrder)}
        title={`Submit Lab Result${resultModalOrder ? ` — ${resultModalOrder.order_number}` : ""}`}
        onClose={() => setResultModalOrder(null)}
      >
        <form onSubmit={submitResult} className="space-y-4">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {modalError}
            </div>
          )}
          <input
            required
            placeholder="Result Value (e.g. 13.8)"
            value={resultForm.result_value}
            onChange={(e) => setResultForm({ ...resultForm, result_value: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="grid grid-cols-2 gap-3">
            <input
              placeholder="Reference Range"
              value={resultForm.reference_range}
              onChange={(e) => setResultForm({ ...resultForm, reference_range: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              placeholder="Unit"
              value={resultForm.unit}
              onChange={(e) => setResultForm({ ...resultForm, unit: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={resultForm.is_abnormal}
              onChange={(e) => setResultForm({ ...resultForm, is_abnormal: e.target.checked })}
            />
            Flag as Abnormal
          </label>
          <textarea
            placeholder="Interpretation"
            value={resultForm.interpretation}
            onChange={(e) => setResultForm({ ...resultForm, interpretation: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setResultModalOrder(null)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Submit Result
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

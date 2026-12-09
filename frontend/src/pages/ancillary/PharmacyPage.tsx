import React, { useEffect, useState } from "react";
import { AlertTriangle, Clock, PackagePlus, Pill, Plus, Trash2 } from "lucide-react";
import { api } from "../../api/client";
import { DataTable } from "../../components/DataTable";
import { Modal } from "../../components/Modal";
import { StatusBadge } from "../../components/StatusBadge";

interface PrescriptionItem {
  id: string;
  medicine: string;
  medicine_name: string;
  dosage: string;
  frequency: string;
  duration_days: number;
  quantity_prescribed: number;
  quantity_dispensed: number;
}

interface Prescription {
  id: string;
  prescription_number: string;
  patient_name: string;
  doctor_name: string;
  status: string;
  prescribed_at: string;
  notes?: string;
  items?: PrescriptionItem[];
}

interface Medicine {
  id: string;
  sku: string;
  name: string;
  generic_name: string;
  category: string;
  dosage_form: string;
  strength: string;
  unit_price: string | number;
  reorder_level: number;
  current_stock: number;
  nearest_expiry_date?: string | null;
  manufacturer?: string;
}

interface PatientOption {
  id: string;
  mrn: string;
  first_name: string;
  last_name: string;
}

interface DoctorOption {
  id: string;
  full_name?: string;
  specialization?: string;
}

interface RxDraftLine {
  medicine: string;
  dosage: string;
  frequency: string;
  duration_days: number;
  quantity_prescribed: number;
  instructions: string;
}

const DOSAGE_FORMS = ["TABLET", "CAPSULE", "SYRUP", "INJECTION", "OINTMENT", "INHALER"] as const;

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

const emptyLine = (): RxDraftLine => ({
  medicine: "",
  dosage: "500mg",
  frequency: "BID (Twice daily)",
  duration_days: 5,
  quantity_prescribed: 10,
  instructions: "",
});

export const PharmacyPage: React.FC = () => {
  const [tab, setTab] = useState<"prescriptions" | "medicines" | "lowstock" | "expiring">("prescriptions");
  const [prescriptions, setPrescriptions] = useState<Prescription[]>([]);
  const [medicines, setMedicines] = useState<Medicine[]>([]);
  const [lowStock, setLowStock] = useState<Medicine[]>([]);
  const [expiringSoon, setExpiringSoon] = useState<Medicine[]>([]);
  const [patients, setPatients] = useState<PatientOption[]>([]);
  const [doctors, setDoctors] = useState<DoctorOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalError, setModalError] = useState<string | null>(null);

  // Search & filters
  const [rxSearch, setRxSearch] = useState("");
  const [rxStatusFilter, setRxStatusFilter] = useState("");
  const [medSearch, setMedSearch] = useState("");
  const [dosageFormFilter, setDosageFormFilter] = useState("");
  const [lowSearch, setLowSearch] = useState("");
  const [expiringDays, setExpiringDays] = useState<number>(30);
  const [expiringSearch, setExpiringSearch] = useState("");

  // Modals
  const [medModalOpen, setMedModalOpen] = useState(false);
  const [batchModalOpen, setBatchModalOpen] = useState(false);
  const [rxModalOpen, setRxModalOpen] = useState(false);

  const [medForm, setMedForm] = useState({
    sku: "",
    name: "",
    generic_name: "",
    category: "Antibiotic",
    dosage_form: "TABLET",
    strength: "500mg",
    unit_price: "5.00",
    reorder_level: 20,
    current_stock: 0,
    manufacturer: "",
    requires_prescription: true,
    interaction_warnings: "",
  });

  const [batchForm, setBatchForm] = useState({
    medicine: "",
    batch_number: "",
    quantity_received: 100,
    quantity_remaining: 100,
    expiry_date: new Date(Date.now() + 180 * 86400000).toISOString().slice(0, 10),
    cost_price: "3.50",
    supplier_name: "",
  });

  const [rxForm, setRxForm] = useState({
    patient: "",
    doctor: "",
    notes: "",
  });
  const [rxLines, setRxLines] = useState<RxDraftLine[]>([emptyLine()]);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const rxParams: Record<string, string> = {};
      if (rxSearch) rxParams.search = rxSearch;
      if (rxStatusFilter) rxParams.status = rxStatusFilter;

      const medParams: Record<string, string> = {};
      if (medSearch) medParams.search = medSearch;
      if (dosageFormFilter) medParams.dosage_form = dosageFormFilter;

      const [rx, med, low, exp, pts, docs] = await Promise.all([
        api.get("/pharmacy/prescriptions/", { params: rxParams }),
        api.get("/pharmacy/medicines/", { params: medParams }),
        api.get("/pharmacy/medicines/low_stock/", { params: lowSearch ? { search: lowSearch } : {} }),
        api.get("/pharmacy/medicines/expiring_soon/", {
          params: { days: expiringDays, ...(expiringSearch ? { search: expiringSearch } : {}) },
        }),
        api.get("/patients/patients/?page_size=100").catch(() => ({ data: { results: [] } })),
        api.get("/doctors/doctors/?page_size=100").catch(() => ({ data: { results: [] } })),
      ]);

      setPrescriptions(rx.data.results ?? []);
      setMedicines(med.data.results ?? []);
      setLowStock(Array.isArray(low.data) ? low.data : low.data.results ?? []);
      setExpiringSoon(Array.isArray(exp.data) ? exp.data : exp.data.results ?? []);
      setPatients(pts.data.results ?? []);
      setDoctors(docs.data.results ?? []);
    } catch {
      setError("Failed to load pharmacy records.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [rxSearch, rxStatusFilter, medSearch, dosageFormFilter, lowSearch, expiringDays, expiringSearch]);

  const dispenseRx = async (id: string) => {
    setError(null);
    try {
      await api.post(`/pharmacy/prescriptions/${id}/dispense/`, {
        counseling_notes: "Dispensed via MediCore Pharmacy Console",
      });
      loadData();
    } catch (err: unknown) {
      setError(extractError(err, "Failed to dispense prescription."));
    }
  };

  const handleAddMedicine = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await api.post("/pharmacy/medicines/", {
        ...medForm,
        unit_price: Number(medForm.unit_price),
        reorder_level: Number(medForm.reorder_level),
        current_stock: Number(medForm.current_stock),
      });
      setMedModalOpen(false);
      setMedForm({
        sku: "",
        name: "",
        generic_name: "",
        category: "Antibiotic",
        dosage_form: "TABLET",
        strength: "500mg",
        unit_price: "5.00",
        reorder_level: 20,
        current_stock: 0,
        manufacturer: "",
        requires_prescription: true,
        interaction_warnings: "",
      });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to add medicine."));
    }
  };

  const handleReceiveBatch = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    try {
      await api.post("/pharmacy/batches/", {
        ...batchForm,
        quantity_received: Number(batchForm.quantity_received),
        quantity_remaining: Number(batchForm.quantity_remaining),
        cost_price: Number(batchForm.cost_price),
      });
      setBatchModalOpen(false);
      setBatchForm({
        medicine: "",
        batch_number: "",
        quantity_received: 100,
        quantity_remaining: 100,
        expiry_date: new Date(Date.now() + 180 * 86400000).toISOString().slice(0, 10),
        cost_price: "3.50",
        supplier_name: "",
      });
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to receive medicine batch."));
    }
  };

  const handleCreatePrescription = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    const validLines = rxLines.filter((l) => l.medicine);
    if (validLines.length === 0) {
      setModalError("Add at least one medicine line item.");
      return;
    }
    try {
      await api.post("/pharmacy/prescriptions/", {
        patient: rxForm.patient,
        doctor: rxForm.doctor,
        notes: rxForm.notes,
        items_input: validLines.map((l) => ({
          medicine: l.medicine,
          dosage: l.dosage,
          frequency: l.frequency,
          duration_days: Number(l.duration_days),
          quantity_prescribed: Number(l.quantity_prescribed),
          instructions: l.instructions,
        })),
      });
      setRxModalOpen(false);
      setRxForm({ patient: "", doctor: "", notes: "" });
      setRxLines([emptyLine()]);
      loadData();
    } catch (err: unknown) {
      setModalError(extractError(err, "Failed to create prescription."));
    }
  };

  const updateLine = (idx: number, patch: Partial<RxDraftLine>) => {
    setRxLines((prev) => prev.map((line, i) => (i === idx ? { ...line, ...patch } : line)));
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {(
            [
              ["prescriptions", "Prescriptions Queue"],
              ["medicines", "Medicine Inventory"],
              ["lowstock", `Low Stock Alerts (${lowStock.length})`],
              ["expiring", `Expiring Soon (${expiringSoon.length})`],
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

        <div className="flex flex-wrap items-center gap-2">
          {lowStock.length > 0 && (
            <div className="inline-flex items-center gap-1.5 rounded-lg border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-800">
              <AlertTriangle className="h-4 w-4" /> {lowStock.length} low stock
            </div>
          )}
          <button
            type="button"
            onClick={() => {
              setModalError(null);
              setRxModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3 py-2 text-xs font-semibold text-white hover:bg-medicore-700"
          >
            <Plus className="h-4 w-4" /> Create Prescription
          </button>
          <button
            type="button"
            onClick={() => {
              setModalError(null);
              setMedModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Pill className="h-4 w-4" /> Add Medicine
          </button>
          <button
            type="button"
            onClick={() => {
              setModalError(null);
              setBatchModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-teal-600 bg-teal-50 px-3 py-2 text-xs font-semibold text-teal-800 hover:bg-teal-100"
          >
            <PackagePlus className="h-4 w-4" /> Receive Batch
          </button>
        </div>
      </div>

      {tab === "prescriptions" && (
        <DataTable
          title="Pharmacy Prescriptions & Dispensing"
          loading={loading}
          error={error}
          data={prescriptions}
          search={rxSearch}
          onSearchChange={setRxSearch}
          actions={
            <select
              value={rxStatusFilter}
              onChange={(e) => setRxStatusFilter(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="">All Statuses</option>
              <option value="PENDING">Pending</option>
              <option value="PARTIALLY_DISPENSED">Partially Dispensed</option>
              <option value="DISPENSED">Dispensed</option>
              <option value="CANCELLED">Cancelled</option>
            </select>
          }
          columns={[
            { key: "prescription_number", header: "Rx #" },
            { key: "patient_name", header: "Patient" },
            { key: "doctor_name", header: "Prescriber" },
            {
              key: "items",
              header: "Medications",
              render: (r) =>
                r.items && r.items.length > 0
                  ? r.items.map((i) => `${i.medicine_name} (${i.quantity_dispensed}/${i.quantity_prescribed})`).join(", ")
                  : "—",
            },
            { key: "status", header: "Status", render: (r) => <StatusBadge status={String(r.status)} /> },
            {
              key: "actions",
              header: "Dispense",
              render: (r) =>
                r.status === "PENDING" || r.status === "PARTIALLY_DISPENSED" ? (
                  <button
                    type="button"
                    onClick={() => dispenseRx(String(r.id))}
                    className="rounded bg-teal-600 px-3 py-1 text-xs font-semibold text-white hover:bg-teal-700"
                  >
                    Dispense Rx
                  </button>
                ) : null,
            },
          ]}
        />
      )}

      {tab === "medicines" && (
        <DataTable
          title="Medicine Formulary & Stock"
          loading={loading}
          error={error}
          data={medicines}
          search={medSearch}
          onSearchChange={setMedSearch}
          actions={
            <select
              value={dosageFormFilter}
              onChange={(e) => setDosageFormFilter(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="">All Dosage Forms</option>
              {DOSAGE_FORMS.map((df) => (
                <option key={df} value={df}>
                  {df}
                </option>
              ))}
            </select>
          }
          columns={[
            { key: "sku", header: "SKU" },
            { key: "name", header: "Medicine" },
            { key: "generic_name", header: "Generic" },
            { key: "dosage_form", header: "Form" },
            { key: "strength", header: "Strength" },
            { key: "current_stock", header: "Stock" },
            { key: "reorder_level", header: "Reorder Level" },
            { key: "nearest_expiry_date", header: "Nearest Expiry" },
            { key: "unit_price", header: "Unit Price ($)" },
          ]}
        />
      )}

      {tab === "lowstock" && (
        <DataTable
          title="Low Stock Medicines Requiring Procurement"
          loading={loading}
          error={error}
          data={lowStock}
          search={lowSearch}
          onSearchChange={setLowSearch}
          columns={[
            { key: "sku", header: "SKU" },
            { key: "name", header: "Medicine" },
            { key: "dosage_form", header: "Form" },
            { key: "current_stock", header: "Current Stock" },
            { key: "reorder_level", header: "Reorder Level" },
            {
              key: "actions",
              header: "Replenish",
              render: (r) => (
                <button
                  type="button"
                  onClick={() => {
                    setModalError(null);
                    setBatchForm((prev) => ({ ...prev, medicine: String(r.id) }));
                    setBatchModalOpen(true);
                  }}
                  className="rounded bg-medicore-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-medicore-700"
                >
                  Receive Batch
                </button>
              ),
            },
          ]}
        />
      )}

      {tab === "expiring" && (
        <DataTable
          title={`Medicines Expiring Within ${expiringDays} Days`}
          loading={loading}
          error={error}
          data={expiringSoon}
          search={expiringSearch}
          onSearchChange={setExpiringSearch}
          actions={
            <div className="inline-flex items-center gap-2">
              <Clock className="h-4 w-4 text-amber-600" />
              <select
                value={expiringDays}
                onChange={(e) => setExpiringDays(Number(e.target.value))}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700"
              >
                <option value={15}>Next 15 Days</option>
                <option value={30}>Next 30 Days</option>
                <option value={60}>Next 60 Days</option>
                <option value={90}>Next 90 Days</option>
              </select>
            </div>
          }
          columns={[
            { key: "sku", header: "SKU" },
            { key: "name", header: "Medicine" },
            { key: "dosage_form", header: "Form" },
            { key: "current_stock", header: "Stock" },
            {
              key: "nearest_expiry_date",
              header: "Nearest Expiry",
              render: (r) => (
                <span className="font-semibold text-amber-700">{r.nearest_expiry_date || "—"}</span>
              ),
            },
            { key: "unit_price", header: "Unit Price ($)" },
          ]}
        />
      )}

      {/* Add Medicine Modal */}
      <Modal open={medModalOpen} title="Add Medicine to Formulary" onClose={() => setMedModalOpen(false)}>
        <form onSubmit={handleAddMedicine} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 sm:col-span-2">
              {modalError}
            </div>
          )}
          <input
            required
            placeholder="SKU (e.g. MED-AMOX-500)"
            value={medForm.sku}
            onChange={(e) => setMedForm({ ...medForm, sku: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            required
            placeholder="Medicine Name"
            value={medForm.name}
            onChange={(e) => setMedForm({ ...medForm, name: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            placeholder="Generic Name"
            value={medForm.generic_name}
            onChange={(e) => setMedForm({ ...medForm, generic_name: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            placeholder="Category (e.g. Antibiotic)"
            value={medForm.category}
            onChange={(e) => setMedForm({ ...medForm, category: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <select
            value={medForm.dosage_form}
            onChange={(e) => setMedForm({ ...medForm, dosage_form: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {DOSAGE_FORMS.map((df) => (
              <option key={df} value={df}>
                {df}
              </option>
            ))}
          </select>
          <input
            placeholder="Strength (e.g. 500mg)"
            value={medForm.strength}
            onChange={(e) => setMedForm({ ...medForm, strength: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Unit Price ($)</label>
            <input
              type="number"
              step="0.01"
              min="0"
              required
              value={medForm.unit_price}
              onChange={(e) => setMedForm({ ...medForm, unit_price: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Reorder Level</label>
            <input
              type="number"
              min="0"
              required
              value={medForm.reorder_level}
              onChange={(e) => setMedForm({ ...medForm, reorder_level: Number(e.target.value) })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <input
            placeholder="Manufacturer"
            value={medForm.manufacturer}
            onChange={(e) => setMedForm({ ...medForm, manufacturer: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={medForm.requires_prescription}
              onChange={(e) => setMedForm({ ...medForm, requires_prescription: e.target.checked })}
            />
            Requires Prescription
          </label>
          <textarea
            placeholder="Interaction Warnings (optional)"
            value={medForm.interaction_warnings}
            onChange={(e) => setMedForm({ ...medForm, interaction_warnings: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:col-span-2"
          />
          <div className="flex justify-end gap-2 sm:col-span-2">
            <button
              type="button"
              onClick={() => setMedModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Save Medicine
            </button>
          </div>
        </form>
      </Modal>

      {/* Receive Medicine Batch Modal */}
      <Modal open={batchModalOpen} title="Receive Medicine Stock Batch" onClose={() => setBatchModalOpen(false)}>
        <form onSubmit={handleReceiveBatch} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 sm:col-span-2">
              {modalError}
            </div>
          )}
          <select
            required
            value={batchForm.medicine}
            onChange={(e) => setBatchForm({ ...batchForm, medicine: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm sm:col-span-2"
          >
            <option value="">Select Medicine...</option>
            {medicines.map((m) => (
              <option key={m.id} value={m.id}>
                {m.sku} — {m.name} ({m.strength || m.dosage_form})
              </option>
            ))}
          </select>
          <input
            required
            placeholder="Batch Number (e.g. B-2026-001)"
            value={batchForm.batch_number}
            onChange={(e) => setBatchForm({ ...batchForm, batch_number: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Expiry Date</label>
            <input
              type="date"
              required
              value={batchForm.expiry_date}
              onChange={(e) => setBatchForm({ ...batchForm, expiry_date: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Quantity Received</label>
            <input
              type="number"
              min="1"
              required
              value={batchForm.quantity_received}
              onChange={(e) => {
                const val = Number(e.target.value);
                setBatchForm({ ...batchForm, quantity_received: val, quantity_remaining: val });
              }}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Quantity Remaining</label>
            <input
              type="number"
              min="0"
              max={batchForm.quantity_received}
              required
              value={batchForm.quantity_remaining}
              onChange={(e) => setBatchForm({ ...batchForm, quantity_remaining: Number(e.target.value) })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Cost Price ($)</label>
            <input
              type="number"
              step="0.01"
              min="0"
              required
              value={batchForm.cost_price}
              onChange={(e) => setBatchForm({ ...batchForm, cost_price: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-600">Supplier Name</label>
            <input
              placeholder="Supplier Name"
              value={batchForm.supplier_name}
              onChange={(e) => setBatchForm({ ...batchForm, supplier_name: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2 sm:col-span-2">
            <button
              type="button"
              onClick={() => setBatchModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white">
              Receive Stock Batch
            </button>
          </div>
        </form>
      </Modal>

      {/* Create Prescription Modal */}
      <Modal open={rxModalOpen} title="Create Multi-Line Prescription" onClose={() => setRxModalOpen(false)}>
        <form onSubmit={handleCreatePrescription} className="space-y-4">
          {modalError && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {modalError}
            </div>
          )}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <select
              required
              value={rxForm.patient}
              onChange={(e) => setRxForm({ ...rxForm, patient: e.target.value })}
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
              value={rxForm.doctor}
              onChange={(e) => setRxForm({ ...rxForm, doctor: e.target.value })}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">Select Prescribing Doctor...</option>
              {doctors.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.full_name || d.id} {d.specialization ? `(${d.specialization})` : ""}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-600">
                Prescribed Medication Lines
              </span>
              <button
                type="button"
                onClick={() => setRxLines((prev) => [...prev, emptyLine()])}
                className="inline-flex items-center gap-1 rounded border border-medicore-300 bg-medicore-50 px-2.5 py-1 text-xs font-semibold text-medicore-700"
              >
                <Plus className="h-3.5 w-3.5" /> Add Line
              </button>
            </div>

            {rxLines.map((line, idx) => (
              <div key={idx} className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3">
                <div className="flex items-center justify-between gap-2">
                  <select
                    required
                    value={line.medicine}
                    onChange={(e) => updateLine(idx, { medicine: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
                  >
                    <option value="">Select Medicine...</option>
                    {medicines.map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.name} ({m.strength || m.dosage_form}) — Stock: {m.current_stock}
                      </option>
                    ))}
                  </select>
                  {rxLines.length > 1 && (
                    <button
                      type="button"
                      onClick={() => setRxLines((prev) => prev.filter((_, i) => i !== idx))}
                      className="rounded p-1.5 text-rose-600 hover:bg-rose-50"
                      aria-label="Remove line"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  )}
                </div>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                  <input
                    required
                    placeholder="Dosage"
                    value={line.dosage}
                    onChange={(e) => updateLine(idx, { dosage: e.target.value })}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                  />
                  <input
                    required
                    placeholder="Frequency"
                    value={line.frequency}
                    onChange={(e) => updateLine(idx, { frequency: e.target.value })}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                  />
                  <input
                    type="number"
                    min="1"
                    required
                    placeholder="Days"
                    value={line.duration_days}
                    onChange={(e) => updateLine(idx, { duration_days: Number(e.target.value) })}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                  />
                  <input
                    type="number"
                    min="1"
                    required
                    placeholder="Qty"
                    value={line.quantity_prescribed}
                    onChange={(e) => updateLine(idx, { quantity_prescribed: Number(e.target.value) })}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                  />
                </div>
                <input
                  placeholder="Instructions (e.g. Take after meals)"
                  value={line.instructions}
                  onChange={(e) => updateLine(idx, { instructions: e.target.value })}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                />
              </div>
            ))}
          </div>

          <textarea
            placeholder="Clinical / Pharmacist Notes (optional)"
            value={rxForm.notes}
            onChange={(e) => setRxForm({ ...rxForm, notes: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setRxModalOpen(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm"
            >
              Cancel
            </button>
            <button type="submit" className="rounded-lg bg-medicore-600 px-4 py-2 text-sm font-semibold text-white">
              Submit Prescription
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

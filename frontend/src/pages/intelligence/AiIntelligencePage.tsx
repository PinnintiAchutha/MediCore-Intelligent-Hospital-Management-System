import React, { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertCircle, Brain, FileSearch, RefreshCw } from "lucide-react";
import { aiApi } from "../../api/client";
import { ChartCard } from "../../components/ChartCard";
import { StatusBadge } from "../../components/StatusBadge";

export const AiIntelligencePage: React.FC = () => {
  const [modelsInfo, setModelsInfo] = useState<Record<string, unknown> | null>(null);
  const [admissionForecast, setAdmissionForecast] = useState<Array<Record<string, unknown>>>([]);
  const [noshowResult, setNoshowResult] = useState<Record<string, unknown> | null>(null);
  const [medicineResult, setMedicineResult] = useState<Record<string, unknown> | null>(null);
  const [ocrResult, setOcrResult] = useState<Record<string, unknown> | null>(null);
  const [resourceResult, setResourceResult] = useState<Record<string, unknown> | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [noshowInput, setNoshowInput] = useState({
    lead_time_days: 14,
    age: 38,
    previous_noshows: 2,
    previous_visits: 4,
    distance_km: 18,
    sms_reminder_sent: false,
    is_monday: true,
    morning_slot: true,
    rain_indicator: false,
    insurance_active: true,
  });
  const [error, setError] = useState<string | null>(null);

  const loadModelsAndDefaultForecast = async () => {
    setError(null);
    try {
      const [m, adm, resOpt, med] = await Promise.all([
        aiApi.get("/models"),
        aiApi.post("/forecast/admissions", { horizon_days: 14, total_beds: 250, current_occupied_beds: 185 }),
        aiApi.post("/optimize/resources", {
          hospital_name: "MediCore Central",
          departments: [
            { department_name: "Emergency", current_patients: 32, incoming_queue: 10, doctors_on_duty: 6, nurses_on_duty: 10, allocated_beds: 30, occupied_beds: 27, avg_wait_minutes: 52, acuity_level: "CRITICAL" },
            { department_name: "Cardiology", current_patients: 24, incoming_queue: 4, doctors_on_duty: 5, nurses_on_duty: 10, allocated_beds: 40, occupied_beds: 31, avg_wait_minutes: 25, acuity_level: "HIGH" },
            { department_name: "Pediatrics", current_patients: 18, incoming_queue: 2, doctors_on_duty: 4, nurses_on_duty: 9, allocated_beds: 35, occupied_beds: 21, avg_wait_minutes: 18, acuity_level: "MODERATE" },
          ],
        }),
        aiApi.post("/forecast/medicine", {
          medicine_name: "Amoxicillin 500mg",
          medicine_category: "ANTIBIOTIC",
          current_stock_units: 420,
          daily_opd_volume: 160,
          active_ipd_count: 110,
          prev_7d_avg_dispensed: 45,
          prev_30d_avg_dispensed: 42,
          horizon_days: 14,
        }),
      ]);
      setModelsInfo(m.data);
      setAdmissionForecast(adm.data.forecasts ?? []);
      setResourceResult(resOpt.data);
      setMedicineResult(med.data);
    } catch {
      setError("Local FastAPI AI service (port 8001) is not reachable. Start `uvicorn app.main:app --port 8001` inside `ai_service/`.");
    }
  };

  useEffect(() => {
    loadModelsAndDefaultForecast();
  }, []);

  const predictNoShow = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await aiApi.post("/predict/noshow", noshowInput);
      setNoshowResult(res.data);
    } catch {
      setError("Failed to run no-show prediction.");
    }
  };

  const runOcr = async () => {
    if (!selectedFile) return;
    const formData = new FormData();
    formData.append("file", selectedFile);
    try {
      const res = await aiApi.post("/ocr/extract", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setOcrResult(res.data);
    } catch {
      setError("OCR extraction failed.");
    }
  };

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
        <div className="flex items-center gap-2 font-semibold">
          <AlertCircle className="h-4 w-4" /> Clinical AI Decision-Support Guardrail
        </div>
        <p className="mt-1">
          All MediCore AI/ML models execute 100% locally on synthetic datasets for operational forecasting,
          scheduling optimization, and document triage. Models do NOT independently diagnose patients,
          prescribe medicines, or replace qualified clinicians.
        </p>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">{error}</div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <ChartCard
          title="14-Day Hospital Admission & Bed Occupancy Forecast"
          subtitle="Scikit-learn Gradient Boosting local inference"
          rightSlot={
            <button
              type="button"
              onClick={loadModelsAndDefaultForecast}
              className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs"
            >
              <RefreshCw className="h-3.5 w-3.5" /> Refresh
            </button>
          }
        >
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={admissionForecast}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Area type="monotone" dataKey="predicted_admissions" stroke="#1d6fe8" fill="#bfdbfe" />
              <Area type="monotone" dataKey="predicted_bed_occupancy_pct" stroke="#0d9488" fill="#99f6e4" />
            </AreaChart>
          </ResponsiveContainer>
        </ChartCard>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center gap-2">
            <Brain className="h-5 w-5 text-medicore-600" />
            <h3 className="text-base font-semibold text-slate-900">Appointment No-Show Risk Predictor</h3>
          </div>
          <form onSubmit={predictNoShow} className="grid grid-cols-2 gap-3 text-xs">
            <label>
              Lead Time (Days)
              <input
                type="number"
                value={noshowInput.lead_time_days}
                onChange={(e) => setNoshowInput({ ...noshowInput, lead_time_days: Number(e.target.value) })}
                className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5"
              />
            </label>
            <label>
              Patient Age
              <input
                type="number"
                value={noshowInput.age}
                onChange={(e) => setNoshowInput({ ...noshowInput, age: Number(e.target.value) })}
                className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5"
              />
            </label>
            <label>
              Prior No-Shows
              <input
                type="number"
                value={noshowInput.previous_noshows}
                onChange={(e) => setNoshowInput({ ...noshowInput, previous_noshows: Number(e.target.value) })}
                className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5"
              />
            </label>
            <label>
              Distance (km)
              <input
                type="number"
                value={noshowInput.distance_km}
                onChange={(e) => setNoshowInput({ ...noshowInput, distance_km: Number(e.target.value) })}
                className="mt-1 w-full rounded border border-slate-300 px-2.5 py-1.5"
              />
            </label>
            <button
              type="submit"
              className="col-span-2 rounded-lg bg-medicore-600 py-2 text-xs font-semibold text-white hover:bg-medicore-700"
            >
              Predict No-Show Probability
            </button>
          </form>

          {noshowResult && (
            <div className="mt-4 rounded-lg bg-slate-50 p-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-semibold">
                  No-Show Probability: {(Number(noshowResult.no_show_probability) * 100).toFixed(1)}%
                </span>
                <StatusBadge status={String(noshowResult.risk_tier)} />
              </div>
              <p className="mt-1 text-slate-600">
                {Array.isArray(noshowResult.recommended_interventions)
                  ? (noshowResult.recommended_interventions as string[]).join("; ")
                  : ""}
              </p>
            </div>
          )}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center gap-2">
            <FileSearch className="h-5 w-5 text-teal-600" />
            <h3 className="text-base font-semibold text-slate-900">
              Medical Document OCR & Classification
            </h3>
          </div>
          <p className="mb-3 text-xs text-slate-500">
            Upload a PNG, JPG, PDF, or TXT clinical document for local OpenCV/OCR extraction and TF-IDF classification.
          </p>
          <div className="flex items-center gap-3">
            <input
              type="file"
              accept=".png,.jpg,.jpeg,.pdf,.txt"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              className="text-xs"
            />
            <button
              type="button"
              onClick={runOcr}
              disabled={!selectedFile}
              className="rounded-lg bg-teal-600 px-3.5 py-2 text-xs font-semibold text-white disabled:opacity-40"
            >
              Run Local OCR
            </button>
          </div>
          {ocrResult && (
            <div className="mt-4 rounded-lg bg-slate-900 p-3 text-xs text-slate-100">
              <div>
                Category: {String(ocrResult.predicted_document_type)} (Confidence:{" "}
                {String(ocrResult.classification_confidence)})
              </div>
              <div>Engine: {String(ocrResult.ocr_engine_used)}</div>
              <pre className="mt-2 max-h-40 overflow-auto whitespace-pre-wrap text-slate-300">
                {String(ocrResult.extracted_text)}
              </pre>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="mb-2 text-base font-semibold text-slate-900">
            Medicine Forecast & Resource Optimization Snapshot
          </h3>
          {medicineResult && (
            <div className="mb-4 rounded-lg border border-slate-200 p-3 text-xs">
              <div className="font-semibold text-slate-900">
                {String(medicineResult.medicine_name)} — 14-Day Predicted Demand:{" "}
                {String(medicineResult.total_predicted_demand)} units
              </div>
              <div className="mt-1 text-slate-600">
                Suggested Reorder: {String(medicineResult.suggested_reorder_quantity)} units | Days Until Stockout:{" "}
                {String(medicineResult.days_until_stockout ?? "Adequate")}
              </div>
            </div>
          )}
          {resourceResult && (
            <pre className="max-h-56 overflow-auto rounded-lg bg-slate-50 p-3 text-xs text-slate-800">
              {JSON.stringify(resourceResult.department_analyses, null, 2)}
            </pre>
          )}
        </div>
      </div>

      {modelsInfo && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="mb-2 text-base font-semibold text-slate-900">
            Trained Model Registry, Accuracy Metrics & Limitations
          </h3>
          <pre className="max-h-72 overflow-auto rounded-lg bg-slate-900 p-4 text-xs text-slate-100">
            {JSON.stringify(modelsInfo, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
};

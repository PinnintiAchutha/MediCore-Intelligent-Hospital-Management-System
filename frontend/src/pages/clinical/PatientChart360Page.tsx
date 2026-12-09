import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { Activity, AlertTriangle, ArrowLeft, FileText, HeartPulse, ShieldAlert } from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../../api/client";
import { StatCard } from "../../components/StatCard";
import { ChartCard } from "../../components/ChartCard";
import { StatusBadge } from "../../components/StatusBadge";
import { DataTable, Column } from "../../components/DataTable";
import { computeAnthropometrics, computeNEWS2Score } from "../../utils/clinicalCalculators";

interface PatientSummaryData {
  id: string;
  mrn: string;
  first_name: string;
  last_name: string;
  gender: string;
  date_of_birth: string;
  blood_group: string;
  phone: string;
}

interface VitalRow {
  id: string;
  recorded_at?: string;
  systolic_bp?: number | null;
  diastolic_bp?: number | null;
  heart_rate?: number | null;
  temperature_c?: number | null;
  spo2_percent?: number | null;
  respiratory_rate?: number | null;
  weight_kg?: number | null;
  height_cm?: number | null;
  bmi?: number | null;
  is_abnormal?: boolean;
}

interface TimelineItem {
  id: string;
  event_type: string;
  summary: string;
  timestamp: string;
}

export const PatientChart360Page: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [patient, setPatient] = useState<PatientSummaryData | null>(null);
  const [vitals, setVitals] = useState<VitalRow[]>([]);
  const [allergies, setAllergies] = useState<Array<{ id: string; allergen: string; severity: string; reaction: string }>>([]);
  const [diagnoses, setDiagnoses] = useState<Array<{ id: string; icd10_code: string; description: string; status: string }>>([]);
  const [timeline, setTimeline] = useState<TimelineItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadChart = async () => {
      if (!id) return;
      setLoading(true);
      setError(null);
      try {
        const [pRes, vRes, aRes, dRes, tRes] = await Promise.all([
          api.get(`/patients/patients/${id}/`),
          api.get(`/emr/vitals/?patient=${id}&page_size=20`),
          api.get(`/emr/allergies/?patient=${id}&page_size=20`),
          api.get(`/emr/diagnoses/?patient=${id}&page_size=20`),
          api.get(`/emr/medical-records/patient_timeline/?patient_id=${id}`),
        ]);
        setPatient(pRes.data ?? null);
        setVitals(vRes.data?.results ?? vRes.data ?? []);
        setAllergies(aRes.data?.results ?? aRes.data ?? []);
        setDiagnoses(dRes.data?.results ?? dRes.data ?? []);
        const events = tRes.data?.events ?? tRes.data?.timeline ?? [];
        setTimeline(Array.isArray(events) ? events : []);
      } catch {
        setError("Unable to load 360-degree clinical chart for this patient.");
      } finally {
        setLoading(false);
      }
    };
    void loadChart();
  }, [id]);

  const latestVital = vitals[0];
  const news2 = latestVital
    ? computeNEWS2Score({
        respiratoryRate: latestVital.respiratory_rate,
        spo2Percent: latestVital.spo2_percent,
        temperatureC: latestVital.temperature_c,
        systolicBp: latestVital.systolic_bp,
        heartRate: latestVital.heart_rate,
      })
    : null;

  const anthro =
    latestVital?.weight_kg && latestVital?.height_cm
      ? computeAnthropometrics(Number(latestVital.weight_kg), Number(latestVital.height_cm))
      : null;

  const chartData = [...vitals]
    .reverse()
    .map((v, idx) => ({
      label: v.recorded_at ? String(v.recorded_at).slice(5, 16) : `Obs ${idx + 1}`,
      hr: Number(v.heart_rate ?? 0),
      sbp: Number(v.systolic_bp ?? 0),
      spo2: Number(v.spo2_percent ?? 0),
    }));

  const diagColumns: Column<{ id: string; icd10_code: string; description: string; status: string }>[] = [
    { key: "icd10_code", header: "ICD-10", render: (r) => <span className="font-mono font-semibold">{r.icd10_code}</span> },
    { key: "description", header: "Condition" },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link
            to="/patients"
            className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700"
          >
            <ArrowLeft className="h-4 w-4" /> Patients
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">
              {patient ? `${patient.first_name} ${patient.last_name}` : "Patient 360 Chart"}
            </h1>
            <p className="text-sm text-slate-500">
              {patient ? `MRN ${patient.mrn} • DOB ${patient.date_of_birth} • Blood ${patient.blood_group}` : "Loading clinical demographics..."}
            </p>
          </div>
        </div>
        {news2 && (
          <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-900">
            <span className="font-bold">NEWS2 Advisory Score: {news2.totalScore}</span> ({news2.acuityBand}) — {news2.escalationAdvice}
          </div>
        )}
      </div>

      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div>}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Latest Heart Rate"
          value={latestVital?.heart_rate ? `${latestVital.heart_rate} bpm` : "—"}
          accent="rose"
          icon={<HeartPulse className="h-5 w-5" />}
        />
        <StatCard
          title="Latest SpO2"
          value={latestVital?.spo2_percent ? `${latestVital.spo2_percent}%` : "—"}
          accent="blue"
          icon={<Activity className="h-5 w-5" />}
        />
        <StatCard
          title="BMI / BSA"
          value={anthro ? `${anthro.bmi} (${anthro.bsaMostellerM2} m²)` : "—"}
          subtitle={anthro ? anthro.bmiCategory : "No measurements"}
          accent="teal"
        />
        <StatCard
          title="Active Allergies"
          value={allergies.length}
          accent={allergies.length > 0 ? "amber" : "emerald"}
          icon={<AlertTriangle className="h-5 w-5" />}
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <ChartCard title="Bedside Vitals Trend (HR, SBP & SpO2)">
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                  <YAxis />
                  <Tooltip />
                  <Line type="monotone" dataKey="sbp" name="Systolic BP" stroke="#2563eb" strokeWidth={2} />
                  <Line type="monotone" dataKey="hr" name="Heart Rate" stroke="#e11d48" strokeWidth={2} />
                  <Line type="monotone" dataKey="spo2" name="SpO2 %" stroke="#0d9488" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-900">
            <ShieldAlert className="h-4 w-4 text-amber-600" /> Documented Allergies
          </h2>
          {allergies.length === 0 ? (
            <p className="text-xs text-slate-500">No known drug/food allergies recorded.</p>
          ) : (
            <ul className="space-y-2">
              {allergies.map((a) => (
                <li key={a.id} className="rounded-lg border border-amber-100 bg-amber-50/70 p-2.5 text-xs">
                  <div className="flex items-center justify-between font-semibold text-slate-900">
                    <span>{a.allergen}</span>
                    <StatusBadge status={a.severity} />
                  </div>
                  <p className="mt-1 text-slate-600">{a.reaction}</p>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <DataTable title="Problem List & Diagnoses" columns={diagColumns} data={diagnoses} loading={loading} />
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-900">
            <FileText className="h-4 w-4 text-blue-600" /> Longitudinal Encounter Timeline
          </h2>
          {timeline.length === 0 ? (
            <p className="text-xs text-slate-500">No timeline events recorded yet.</p>
          ) : (
            <div className="space-y-3">
              {timeline.map((ev) => (
                <div key={ev.id} className="border-l-2 border-blue-500 pl-3 text-xs">
                  <p className="font-semibold text-slate-900">{ev.event_type}</p>
                  <p className="text-slate-600">{ev.summary}</p>
                  <p className="text-[11px] text-slate-400">{ev.timestamp}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

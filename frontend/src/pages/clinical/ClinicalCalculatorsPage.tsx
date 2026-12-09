import React, { useState } from "react";
import { Calculator, HeartPulse, ShieldAlert } from "lucide-react";
import {
  computeAnionGap,
  computeAnthropometrics,
  computeHemodynamics,
  computeNEWS2Score,
  detectAllergyConflicts,
  estimateCreatinineClearance,
} from "../../utils/clinicalCalculators";
import { StatCard } from "../../components/StatCard";

export const ClinicalCalculatorsPage: React.FC = () => {
  // NEWS2 inputs
  const [rr, setRr] = useState(18);
  const [spo2, setSpo2] = useState(97);
  const [onO2, setOnO2] = useState(false);
  const [temp, setTemp] = useState(37.1);
  const [sbp, setSbp] = useState(118);
  const [dbp, setDbp] = useState(76);
  const [hr, setHr] = useState(82);
  const [avpu, setAvpu] = useState<"A" | "V" | "P" | "U">("A");

  // Anthropometrics + Renal + Electrolyte inputs
  const [weightKg, setWeightKg] = useState(68);
  const [heightCm, setHeightCm] = useState(170);
  const [ageYears, setAgeYears] = useState(54);
  const [sex, setSex] = useState<"M" | "F">("M");
  const [creatinine, setCreatinine] = useState(1.1);
  const [sodium, setSodium] = useState(140);
  const [chloride, setChloride] = useState(104);
  const [bicarb, setBicarb] = useState(24);

  // Quick medication cross-reactivity check
  const [allergyList, setAllergyList] = useState("Penicillin, Sulfa");
  const [medQuery, setMedQuery] = useState("Amoxicillin 500mg");

  const news2 = computeNEWS2Score({
    respiratoryRate: rr,
    spo2Percent: spo2,
    onSupplementalO2: onO2,
    temperatureC: temp,
    systolicBp: sbp,
    heartRate: hr,
    consciousness: avpu,
  });

  const hemo = sbp > 0 && dbp >= 0 && hr > 0 ? computeHemodynamics(sbp, dbp, hr) : null;
  const anthro = weightKg > 0 && heightCm > 0 ? computeAnthropometrics(weightKg, heightCm) : null;
  const renal =
    ageYears > 0 && ageYears < 140 && weightKg > 0 && creatinine > 0
      ? estimateCreatinineClearance({ ageYears, weightKg, serumCreatinineMgDl: creatinine, sex })
      : null;
  const gap = computeAnionGap(sodium, chloride, bicarb);

  const parsedAllergies = allergyList
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean)
    .map((allergen) => ({ allergen, severity: "HIGH" }));
  const conflicts = detectAllergyConflicts(parsedAllergies, medQuery);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Bedside Clinical Decision Calculators</h1>
        <p className="text-sm text-slate-500">
          Validated physiological scoring (NEWS2, Shock Index, Cockcroft-Gault CrCl, Anion Gap) and allergy cross-check aid
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="NEWS2 Acuity Score"
          value={`${news2.totalScore} (${news2.acuityBand})`}
          subtitle={news2.escalationAdvice}
          accent={news2.acuityBand === "HIGH" ? "rose" : news2.acuityBand === "MEDIUM" ? "amber" : "emerald"}
          icon={<HeartPulse className="h-5 w-5" />}
        />
        <StatCard
          title="MAP & Shock Index"
          value={hemo ? `${hemo.meanArterialPressure} mmHg / ${hemo.shockIndex}` : "—"}
          subtitle={hemo ? `Shock Risk: ${hemo.shockRisk}` : "Check BP & HR"}
          accent={hemo?.shockRisk === "ELEVATED" ? "rose" : "blue"}
        />
        <StatCard
          title="Cockcroft-Gault CrCl"
          value={renal ? `${renal.crClMlMin} mL/min` : "—"}
          subtitle={renal?.renalStageHint}
          accent="teal"
          icon={<Calculator className="h-5 w-5" />}
        />
        <StatCard
          title="BMI / Anion Gap"
          value={`${anthro ? anthro.bmi : "—"} | AG ${gap.anionGap}`}
          subtitle={gap.interpretation}
          accent={gap.interpretation === "HIGH_AG_ACIDOSIS" ? "amber" : "blue"}
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="mb-4 text-base font-semibold text-slate-900">Vital Signs & Hemodynamics</h2>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <label className="block">
              <span className="font-semibold text-slate-600">Resp Rate (/min)</span>
              <input type="number" value={rr} onChange={(e) => setRr(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </label>
            <label className="block">
              <span className="font-semibold text-slate-600">SpO2 (%)</span>
              <input type="number" value={spo2} onChange={(e) => setSpo2(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </label>
            <label className="block">
              <span className="font-semibold text-slate-600">Systolic BP</span>
              <input type="number" value={sbp} onChange={(e) => setSbp(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </label>
            <label className="block">
              <span className="font-semibold text-slate-600">Diastolic BP</span>
              <input type="number" value={dbp} onChange={(e) => setDbp(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </label>
            <label className="block">
              <span className="font-semibold text-slate-600">Heart Rate (bpm)</span>
              <input type="number" value={hr} onChange={(e) => setHr(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </label>
            <label className="block">
              <span className="font-semibold text-slate-600">Temperature (°C)</span>
              <input type="number" step="0.1" value={temp} onChange={(e) => setTemp(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </label>
            <label className="block">
              <span className="font-semibold text-slate-600">Consciousness (AVPU)</span>
              <select value={avpu} onChange={(e) => setAvpu(e.target.value as "A" | "V" | "P" | "U")} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                <option value="A">Alert (A)</option>
                <option value="V">Voice (V)</option>
                <option value="P">Pain (P)</option>
                <option value="U">Unresponsive (U)</option>
              </select>
            </label>
            <label className="flex items-center gap-2 pt-5 font-semibold text-slate-700">
              <input type="checkbox" checked={onO2} onChange={(e) => setOnO2(e.target.checked)} />
              Supplemental O2
            </label>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="mb-4 text-base font-semibold text-slate-900">Renal Dosing, Electrolytes & Allergies</h2>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <label className="block">
              <span className="font-semibold text-slate-600">Weight (kg)</span>
              <input type="number" value={weightKg} onChange={(e) => setWeightKg(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </label>
            <label className="block">
              <span className="font-semibold text-slate-600">Height (cm)</span>
              <input type="number" value={heightCm} onChange={(e) => setHeightCm(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </label>
            <label className="block">
              <span className="font-semibold text-slate-600">Age (Years)</span>
              <input type="number" value={ageYears} onChange={(e) => setAgeYears(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </label>
            <label className="block">
              <span className="font-semibold text-slate-600">Biological Sex</span>
              <select value={sex} onChange={(e) => setSex(e.target.value as "M" | "F")} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
                <option value="M">Male</option>
                <option value="F">Female</option>
              </select>
            </label>
            <label className="block">
              <span className="font-semibold text-slate-600">Serum Creatinine (mg/dL)</span>
              <input type="number" step="0.1" value={creatinine} onChange={(e) => setCreatinine(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </label>
            <label className="block">
              <span className="font-semibold text-slate-600">Na / Cl / HCO3</span>
              <div className="mt-1 grid grid-cols-3 gap-1">
                <input aria-label="Sodium" type="number" value={sodium} onChange={(e) => setSodium(Number(e.target.value))} className="rounded border border-slate-300 px-2 py-2 text-xs" />
                <input aria-label="Chloride" type="number" value={chloride} onChange={(e) => setChloride(Number(e.target.value))} className="rounded border border-slate-300 px-2 py-2 text-xs" />
                <input aria-label="Bicarbonate" type="number" value={bicarb} onChange={(e) => setBicarb(Number(e.target.value))} className="rounded border border-slate-300 px-2 py-2 text-xs" />
              </div>
            </label>
          </div>

          <div className="mt-4 space-y-2 border-t border-slate-200 pt-4 text-xs">
            <label className="block">
              <span className="font-semibold text-slate-600">Documented Allergies (comma-separated)</span>
              <input value={allergyList} onChange={(e) => setAllergyList(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </label>
            <label className="block">
              <span className="font-semibold text-slate-600">Proposed Medication Screener</span>
              <input value={medQuery} onChange={(e) => setMedQuery(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            </label>
            {conflicts.length > 0 ? (
              <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-rose-800">
                <p className="flex items-center gap-1 font-semibold">
                  <ShieldAlert className="h-4 w-4" /> Cross-Reactivity Alert
                </p>
                {conflicts.map((c, idx) => (
                  <p key={idx} className="mt-1">{c.reason}</p>
                ))}
              </div>
            ) : (
              <p className="text-emerald-700">No direct or class cross-reactivity detected for this query.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

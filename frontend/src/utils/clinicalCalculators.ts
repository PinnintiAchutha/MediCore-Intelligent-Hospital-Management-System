/**
 * Clinical Early Warning, Physiological, and Dosing Support Utilities.
 *
 * Notice: These calculations provide standardized clinical decision-support scores
 * for qualified clinicians only and never replace medical judgment.
 */

export type AcuityBand = "LOW" | "LOW_MEDIUM" | "MEDIUM" | "HIGH";

export interface VitalScoreInput {
  respiratoryRate?: number | null;
  spo2Percent?: number | null;
  onSupplementalO2?: boolean;
  temperatureC?: number | null;
  systolicBp?: number | null;
  heartRate?: number | null;
  consciousness?: "A" | "V" | "P" | "U";
}

export interface EarlyWarningResult {
  totalScore: number;
  maxSingleParameter: number;
  acuityBand: AcuityBand;
  escalationAdvice: string;
  breakdown: Record<string, number>;
}

/**
 * Computes a standardized NEWS2-aligned Early Warning Score from bedside vitals.
 */
export function computeNEWS2Score(vitals: VitalScoreInput): EarlyWarningResult {
  const breakdown: Record<string, number> = {
    respiratoryRate: 0,
    spo2: 0,
    supplementalO2: vitals.onSupplementalO2 ? 2 : 0,
    temperature: 0,
    systolicBp: 0,
    heartRate: 0,
    consciousness: vitals.consciousness && vitals.consciousness !== "A" ? 3 : 0,
  };

  const rr = vitals.respiratoryRate;
  if (typeof rr === "number" && Number.isFinite(rr)) {
    if (rr <= 8 || rr >= 25) breakdown.respiratoryRate = 3;
    else if (rr >= 21) breakdown.respiratoryRate = 2;
    else if (rr <= 11) breakdown.respiratoryRate = 1;
  }

  const spo2 = vitals.spo2Percent;
  if (typeof spo2 === "number" && Number.isFinite(spo2)) {
    if (spo2 <= 91) breakdown.spo2 = 3;
    else if (spo2 <= 93) breakdown.spo2 = 2;
    else if (spo2 <= 95) breakdown.spo2 = 1;
  }

  const temp = vitals.temperatureC;
  if (typeof temp === "number" && Number.isFinite(temp)) {
    if (temp <= 35.0) breakdown.temperature = 3;
    else if (temp >= 39.1) breakdown.temperature = 2;
    else if (temp <= 36.0 || temp >= 38.1) breakdown.temperature = 1;
  }

  const sbp = vitals.systolicBp;
  if (typeof sbp === "number" && Number.isFinite(sbp)) {
    if (sbp <= 90 || sbp >= 220) breakdown.systolicBp = 3;
    else if (sbp <= 100) breakdown.systolicBp = 2;
    else if (sbp <= 110) breakdown.systolicBp = 1;
  }

  const hr = vitals.heartRate;
  if (typeof hr === "number" && Number.isFinite(hr)) {
    if (hr <= 40 || hr >= 131) breakdown.heartRate = 3;
    else if (hr >= 111) breakdown.heartRate = 2;
    else if (hr <= 50 || hr >= 91) breakdown.heartRate = 1;
  }

  const values = Object.values(breakdown);
  const totalScore = values.reduce((acc, v) => acc + v, 0);
  const maxSingleParameter = Math.max(...values, 0);

  let acuityBand: AcuityBand = "LOW";
  let escalationAdvice = "Routine ward monitoring every 12 hours per protocol.";
  if (totalScore >= 7) {
    acuityBand = "HIGH";
    escalationAdvice = "Urgent critical care / senior physician assessment and continuous monitoring.";
  } else if (totalScore >= 5) {
    acuityBand = "MEDIUM";
    escalationAdvice = "Urgent ward physician review within 30 minutes; hourly vital signs.";
  } else if (maxSingleParameter === 3 || totalScore >= 1) {
    acuityBand = maxSingleParameter === 3 ? "LOW_MEDIUM" : "LOW";
    escalationAdvice =
      maxSingleParameter === 3
        ? "Single-parameter red trigger: registered nurse prompt review within 15 minutes."
        : "Repeat observations every 4–6 hours per unit baseline.";
  }

  return { totalScore, maxSingleParameter, acuityBand, escalationAdvice, breakdown };
}

export interface HemodynamicMetrics {
  meanArterialPressure: number;
  pulsePressure: number;
  shockIndex: number;
  shockRisk: "NORMAL" | "BORDERLINE" | "ELEVATED";
}

/**
 * Computes MAP = DBP + (SBP - DBP) / 3 and Shock Index = HR / SBP.
 */
export function computeHemodynamics(
  systolicBp: number,
  diastolicBp: number,
  heartRate: number
): HemodynamicMetrics {
  if (systolicBp <= 0 || diastolicBp < 0 || heartRate <= 0) {
    throw new Error("Hemodynamic inputs must be positive physiological values.");
  }
  const pulsePressure = Math.round((systolicBp - diastolicBp) * 10) / 10;
  const meanArterialPressure = Math.round((diastolicBp + pulsePressure / 3) * 10) / 10;
  const shockIndex = Math.round((heartRate / systolicBp) * 100) / 100;
  let shockRisk: HemodynamicMetrics["shockRisk"] = "NORMAL";
  if (shockIndex >= 1.0) shockRisk = "ELEVATED";
  else if (shockIndex >= 0.8) shockRisk = "BORDERLINE";
  return { meanArterialPressure, pulsePressure, shockIndex, shockRisk };
}

export interface AnthropometricResult {
  bmi: number;
  bmiCategory: "UNDERWEIGHT" | "NORMAL" | "OVERWEIGHT" | "OBESE";
  bsaMostellerM2: number;
}

/**
 * Computes BMI and Mosteller Body Surface Area (m^2).
 */
export function computeAnthropometrics(weightKg: number, heightCm: number): AnthropometricResult {
  if (weightKg <= 0 || heightCm <= 0) {
    throw new Error("Weight and height must be greater than zero.");
  }
  const heightM = heightCm / 100;
  const bmi = Math.round((weightKg / (heightM * heightM)) * 10) / 10;
  const bsaMostellerM2 = Math.round(Math.sqrt((heightCm * weightKg) / 3600) * 100) / 100;
  let bmiCategory: AnthropometricResult["bmiCategory"] = "NORMAL";
  if (bmi < 18.5) bmiCategory = "UNDERWEIGHT";
  else if (bmi < 25) bmiCategory = "NORMAL";
  else if (bmi < 30) bmiCategory = "OVERWEIGHT";
  else bmiCategory = "OBESE";
  return { bmi, bmiCategory, bsaMostellerM2 };
}

/**
 * Cockcroft-Gault Creatinine Clearance estimation (mL/min).
 */
export function estimateCreatinineClearance(params: {
  ageYears: number;
  weightKg: number;
  serumCreatinineMgDl: number;
  sex: "M" | "F";
}): { crClMlMin: number; renalStageHint: string } {
  const { ageYears, weightKg, serumCreatinineMgDl, sex } = params;
  if (ageYears <= 0 || ageYears >= 140) throw new Error("Age must be between 1 and 139.");
  if (weightKg <= 0) throw new Error("Weight must be positive.");
  if (serumCreatinineMgDl <= 0) throw new Error("Serum creatinine must be positive.");

  const base = ((140 - ageYears) * weightKg) / (72 * serumCreatinineMgDl);
  const adjusted = sex === "F" ? base * 0.85 : base;
  const crClMlMin = Math.round(adjusted * 10) / 10;

  let renalStageHint = "Preserved clearance (>= 90 mL/min)";
  if (crClMlMin < 15) renalStageHint = "Severe impairment (< 15 mL/min) — nephrology/renal dosing check required";
  else if (crClMlMin < 30) renalStageHint = "Markedly reduced (15–29 mL/min) — renal dose adjustment advised";
  else if (crClMlMin < 60) renalStageHint = "Moderate reduction (30–59 mL/min) — check nephrotoxic meds";
  else if (crClMlMin < 90) renalStageHint = "Mild reduction (60–89 mL/min)";

  return { crClMlMin, renalStageHint };
}

/**
 * Serum Anion Gap = Na - (Cl + HCO3).
 */
export function computeAnionGap(sodium: number, chloride: number, bicarbonate: number): {
  anionGap: number;
  interpretation: "LOW" | "NORMAL" | "HIGH_AG_ACIDOSIS";
} {
  const anionGap = Math.round((sodium - (chloride + bicarbonate)) * 10) / 10;
  let interpretation: "LOW" | "NORMAL" | "HIGH_AG_ACIDOSIS" = "NORMAL";
  if (anionGap > 12) interpretation = "HIGH_AG_ACIDOSIS";
  else if (anionGap < 4) interpretation = "LOW";
  return { anionGap, interpretation };
}

/**
 * Checks prescribed drug names or classes against documented patient allergies.
 */
export function detectAllergyConflicts(
  allergies: Array<{ allergen: string; severity?: string }>,
  medicationName: string
): Array<{ allergen: string; severity: string; reason: string }> {
  const med = medicationName.trim().toLowerCase();
  if (!med) return [];
  const crossReactivity: Record<string, string[]> = {
    penicillin: ["amoxicillin", "ampicillin", "piperacillin", "tazobactam", "augmentin"],
    sulfa: ["sulfamethoxazole", "trimethoprim", "bactrim", "furosemide", "celecoxib"],
    nsaid: ["ibuprofen", "naproxen", "diclofenac", "ketorolac", "aspirin"],
    cephalosporin: ["ceftriaxone", "cefazolin", "cephalexin", "cefepime"],
  };

  const hits: Array<{ allergen: string; severity: string; reason: string }> = [];
  for (const entry of allergies) {
    const alg = entry.allergen.trim().toLowerCase();
    if (!alg) continue;
    if (med.includes(alg) || alg.includes(med)) {
      hits.push({
        allergen: entry.allergen,
        severity: entry.severity || "UNKNOWN",
        reason: `Direct name match against documented allergy '${entry.allergen}'.`,
      });
      continue;
    }
    for (const [group, members] of Object.entries(crossReactivity)) {
      if (alg.includes(group) && members.some((m) => med.includes(m))) {
        hits.push({
          allergen: entry.allergen,
          severity: entry.severity || "UNKNOWN",
          reason: `Potential ${group} cross-reactivity with documented allergy '${entry.allergen}'.`,
        });
      }
    }
  }
  return hits;
}

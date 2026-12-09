import { describe, expect, it } from "vitest";
import { classifyBloodPressure, classifyBmi, formatCurrency, formatDateTime } from "../utils/formatters";
import { isNonNegativeInteger, isPositiveAmount, isValidEmail, isValidPhone } from "../utils/validators";
import {
  computeAnionGap,
  computeAnthropometrics,
  computeHemodynamics,
  computeNEWS2Score,
  detectAllergyConflicts,
  estimateCreatinineClearance,
} from "../utils/clinicalCalculators";

describe("Formatters, Validators, and Clinical Calculators Exhaustive Matrix", () => {
  it("formats currencies safely across valid numbers, numeric strings, NaN, and nullish values", () => {
    expect(formatCurrency(1250)).toContain("1,250.00");
    expect(formatCurrency("49.5", "INR ")).toBe("INR 49.50");
    expect(formatCurrency("not-a-number")).toBe("$0.00");
    expect(formatCurrency(null)).toBe("$0.00");
    expect(formatCurrency(undefined)).toBe("$0.00");
  });

  it("formats ISO timestamps and falls back gracefully on invalid or empty inputs", () => {
    expect(formatDateTime(null)).toBe("-");
    expect(formatDateTime(undefined)).toBe("-");
    expect(formatDateTime("invalid-date")).toBe("invalid-date");
    const out = formatDateTime("2026-12-09T10:30:00Z");
    expect(out.length).toBeGreaterThan(5);
  });

  it("classifies BMI brackets across full clinical spectrum", () => {
    expect(classifyBmi(null)).toBe("N/A");
    expect(classifyBmi(0)).toBe("N/A");
    expect(classifyBmi(16.8)).toBe("Underweight");
    expect(classifyBmi(22.1)).toBe("Normal");
    expect(classifyBmi(27.5)).toBe("Overweight");
    expect(classifyBmi(34.2)).toBe("Obese");
  });

  it("classifies blood pressure ranges accurately", () => {
    expect(classifyBloodPressure(undefined, 80)).toBe("N/A");
    expect(classifyBloodPressure(120, 80)).toBe("Normal");
    expect(classifyBloodPressure(145, 85)).toBe("Hypertensive");
    expect(classifyBloodPressure(120, 95)).toBe("Hypertensive");
    expect(classifyBloodPressure(85, 65)).toBe("Hypotensive");
    expect(classifyBloodPressure(110, 55)).toBe("Hypotensive");
  });

  it("validates email, phone, positive decimal amounts, and non-negative integers", () => {
    expect(isValidEmail("dr.mehta@medicore.local")).toBe(true);
    expect(isValidEmail("invalid-email")).toBe(false);
    expect(isValidEmail("missing@domain")).toBe(false);

    expect(isValidPhone("+91-9876543210")).toBe(true);
    expect(isValidPhone("555 123-4567")).toBe(true);
    expect(isValidPhone("123")).toBe(false);

    expect(isPositiveAmount("100.50")).toBe(true);
    expect(isPositiveAmount(0)).toBe(false);
    expect(isPositiveAmount(-5)).toBe(false);
    expect(isPositiveAmount("abc")).toBe(false);

    expect(isNonNegativeInteger(0)).toBe(true);
    expect(isNonNegativeInteger(25)).toBe(true);
    expect(isNonNegativeInteger(-1)).toBe(false);
    expect(isNonNegativeInteger(3.14)).toBe(false);
  });

  it("scores NEWS2 extremes and missing optional vitals without NaN", () => {
    const empty = computeNEWS2Score({});
    expect(empty.totalScore).toBe(0);
    expect(empty.acuityBand).toBe("LOW");

    const medium = computeNEWS2Score({
      respiratoryRate: 23,
      spo2Percent: 93,
      temperatureC: 38.5,
      systolicBp: 105,
      heartRate: 112,
      consciousness: "A",
    });
    expect(medium.totalScore).toBe(8);
    expect(medium.acuityBand).toBe("HIGH");

    const brachy = computeNEWS2Score({
      respiratoryRate: 8,
      spo2Percent: 90,
      temperatureC: 34.8,
      systolicBp: 225,
      heartRate: 38,
      onSupplementalO2: true,
      consciousness: "U",
    });
    expect(brachy.totalScore).toBeGreaterThanOrEqual(15);
    expect(brachy.maxSingleParameter).toBe(3);
  });

  it("handles renal staging thresholds across severe to normal kidney function", () => {
    expect(
      estimateCreatinineClearance({ ageYears: 82, weightKg: 55, serumCreatinineMgDl: 4.5, sex: "F" }).renalStageHint
    ).toContain("Severe");
    expect(
      estimateCreatinineClearance({ ageYears: 70, weightKg: 65, serumCreatinineMgDl: 1.5, sex: "M" }).renalStageHint
    ).toContain("Moderate");
    expect(
      estimateCreatinineClearance({ ageYears: 28, weightKg: 78, serumCreatinineMgDl: 0.9, sex: "M" }).renalStageHint
    ).toContain("Preserved");
  });

  it("detects multiple allergy cross-reactivities and hemodynamics edge boundaries", () => {
    expect(computeAnionGap(138, 115, 22).interpretation).toBe("LOW");
    expect(computeHemodynamics(100, 70, 85).shockRisk).toBe("BORDERLINE");
    expect(computeAnthropometrics(45, 175).bmiCategory).toBe("UNDERWEIGHT");
    expect(computeAnthropometrics(82, 175).bmiCategory).toBe("OVERWEIGHT");

    const nsaidHits = detectAllergyConflicts([{ allergen: "NSAID", severity: "SEVERE" }], "Ketorolac IV 30mg");
    expect(nsaidHits).toHaveLength(1);
    const sulfaHits = detectAllergyConflicts([{ allergen: "Sulfa", severity: "MODERATE" }], "Bactrim DS");
    expect(sulfaHits).toHaveLength(1);
    const directHits = detectAllergyConflicts([{ allergen: "Contrast Dye" }], "Iodinated Contrast Dye");
    expect(directHits).toHaveLength(1);
  });
});

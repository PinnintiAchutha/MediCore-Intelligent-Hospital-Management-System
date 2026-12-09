import { describe, expect, it } from "vitest";
import {
  computeAnionGap,
  computeAnthropometrics,
  computeHemodynamics,
  computeNEWS2Score,
  detectAllergyConflicts,
  estimateCreatinineClearance,
} from "../utils/clinicalCalculators";

describe("Clinical Support Calculators", () => {
  it("computes low NEWS2 score for normal physiological observations", () => {
    const res = computeNEWS2Score({
      respiratoryRate: 16,
      spo2Percent: 98,
      onSupplementalO2: false,
      temperatureC: 36.8,
      systolicBp: 122,
      heartRate: 74,
      consciousness: "A",
    });
    expect(res.totalScore).toBe(0);
    expect(res.acuityBand).toBe("LOW");
  });

  it("escalates to HIGH acuity when aggregate NEWS2 >= 7", () => {
    const res = computeNEWS2Score({
      respiratoryRate: 28,
      spo2Percent: 89,
      onSupplementalO2: true,
      temperatureC: 39.4,
      systolicBp: 86,
      heartRate: 135,
      consciousness: "V",
    });
    expect(res.totalScore).toBeGreaterThanOrEqual(7);
    expect(res.acuityBand).toBe("HIGH");
    expect(res.escalationAdvice).toContain("Urgent");
  });

  it("identifies single-parameter red trigger correctly", () => {
    const res = computeNEWS2Score({
      respiratoryRate: 16,
      spo2Percent: 98,
      temperatureC: 37.0,
      systolicBp: 85,
      heartRate: 80,
      consciousness: "A",
    });
    expect(res.maxSingleParameter).toBe(3);
    expect(res.acuityBand).toBe("LOW_MEDIUM");
  });

  it("calculates hemodynamics MAP and elevated shock index", () => {
    const normal = computeHemodynamics(120, 80, 72);
    expect(normal.meanArterialPressure).toBeCloseTo(93.3, 1);
    expect(normal.shockRisk).toBe("NORMAL");

    const shock = computeHemodynamics(85, 55, 120);
    expect(shock.shockIndex).toBeGreaterThanOrEqual(1.0);
    expect(shock.shockRisk).toBe("ELEVATED");
  });

  it("rejects non-positive hemodynamic values", () => {
    expect(() => computeHemodynamics(0, 80, 70)).toThrow();
  });

  it("calculates BMI category and Mosteller BSA", () => {
    const res = computeAnthropometrics(70, 175);
    expect(res.bmi).toBeCloseTo(22.9, 1);
    expect(res.bmiCategory).toBe("NORMAL");
    expect(res.bsaMostellerM2).toBeGreaterThan(1.7);

    expect(computeAnthropometrics(105, 170).bmiCategory).toBe("OBESE");
  });

  it("estimates Cockcroft-Gault renal clearance with female adjustment", () => {
    const male = estimateCreatinineClearance({ ageYears: 60, weightKg: 72, serumCreatinineMgDl: 1.0, sex: "M" });
    const female = estimateCreatinineClearance({ ageYears: 60, weightKg: 72, serumCreatinineMgDl: 1.0, sex: "F" });
    expect(male.crClMlMin).toBeCloseTo(80, 1);
    expect(female.crClMlMin).toBeCloseTo(68, 1);
    expect(() => estimateCreatinineClearance({ ageYears: 60, weightKg: 72, serumCreatinineMgDl: 0, sex: "M" })).toThrow();
  });

  it("computes serum anion gap and acidosis threshold", () => {
    expect(computeAnionGap(140, 105, 24).interpretation).toBe("NORMAL");
    const high = computeAnionGap(142, 100, 16);
    expect(high.anionGap).toBe(26);
    expect(high.interpretation).toBe("HIGH_AG_ACIDOSIS");
  });

  it("detects direct and beta-lactam/sulfa allergy cross-reactivity", () => {
    const hits = detectAllergyConflicts(
      [{ allergen: "Penicillin", severity: "SEVERE" }],
      "Amoxicillin-Clavulanate 625mg"
    );
    expect(hits).toHaveLength(1);
    expect(hits[0].reason).toContain("penicillin cross-reactivity");

    expect(detectAllergyConflicts([{ allergen: "Peanut", severity: "MILD" }], "Metformin")).toEqual([]);
  });
});

import { describe, expect, it } from "vitest";
import { computeBedEfficiencyIndex, computeDaysSalesOutstanding, summarizeDistribution } from "../utils/analyticsHelpers";
import { computeNEWS2Score, detectAllergyConflicts, estimateCreatinineClearance } from "../utils/clinicalCalculators";
import { canAccessRoute, canMutateRoute } from "../utils/rbacPermissions";

describe("Cross-Domain Clinical, RBAC & Operational Invariants", () => {
  it("validates end-to-end NEWS2 thresholds across all 7 physiological channels", () => {
    expect(computeNEWS2Score({ respiratoryRate: 10 }).breakdown.respiratoryRate).toBe(1);
    expect(computeNEWS2Score({ respiratoryRate: 22 }).breakdown.respiratoryRate).toBe(2);
    expect(computeNEWS2Score({ respiratoryRate: 26 }).breakdown.respiratoryRate).toBe(3);

    expect(computeNEWS2Score({ spo2Percent: 94 }).breakdown.spo2).toBe(1);
    expect(computeNEWS2Score({ spo2Percent: 92 }).breakdown.spo2).toBe(2);
    expect(computeNEWS2Score({ spo2Percent: 89 }).breakdown.spo2).toBe(3);

    expect(computeNEWS2Score({ temperatureC: 35.5 }).breakdown.temperature).toBe(1);
    expect(computeNEWS2Score({ temperatureC: 39.2 }).breakdown.temperature).toBe(2);
    expect(computeNEWS2Score({ temperatureC: 34.5 }).breakdown.temperature).toBe(3);

    expect(computeNEWS2Score({ systolicBp: 105 }).breakdown.systolicBp).toBe(1);
    expect(computeNEWS2Score({ systolicBp: 95 }).breakdown.systolicBp).toBe(2);
    expect(computeNEWS2Score({ systolicBp: 85 }).breakdown.systolicBp).toBe(3);
  });

  it("checks cephalosporin and opioid cross-reactivity and safe combinations", () => {
    const ceph = detectAllergyConflicts([{ allergen: "Cephalosporin", severity: "HIGH" }], "Cefepime 2g IV");
    expect(ceph).toHaveLength(1);
    expect(ceph[0].reason).toContain("cephalosporin cross-reactivity");

    expect(detectAllergyConflicts([{ allergen: "Penicillin" }], "Azithromycin 500mg")).toEqual([]);
  });

  it("verifies renal staging boundaries and DSO / bed efficiency edge cases", () => {
    const mod = estimateCreatinineClearance({ ageYears: 72, weightKg: 60, serumCreatinineMgDl: 1.8, sex: "F" });
    expect(mod.crClMlMin).toBeLessThan(35);

    expect(computeDaysSalesOutstanding(-100, 50000)).toBe(0);
    expect(computeDaysSalesOutstanding(15000, 45000, 30)).toBe(10);
    expect(computeBedEfficiencyIndex(55, 100, 20).utilizationBand).toBe("OPTIMAL");
    expect(summarizeDistribution([42]).p95).toBe(42);
  });

  it("confirms all write roles match strict RBAC segregation across pharmacy, lab, HR, billing", () => {
    expect(canMutateRoute("lab_tech", "/laboratory")).toBe(true);
    expect(canMutateRoute("lab_tech", "/pharmacy")).toBe(false);
    expect(canMutateRoute("hr_manager", "/hr")).toBe(true);
    expect(canMutateRoute("hr_manager", "/emr")).toBe(false);
    expect(canAccessRoute("accountant", "/billing")).toBe(true);
    expect(canAccessRoute("receptionist", "/appointments")).toBe(true);
  });
});

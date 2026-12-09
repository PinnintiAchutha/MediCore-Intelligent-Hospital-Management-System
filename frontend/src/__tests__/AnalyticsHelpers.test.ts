import { describe, expect, it } from "vitest";
import {
  computeBedEfficiencyIndex,
  computeDaysSalesOutstanding,
  normalizeTrendSeries,
  summarizeDistribution,
} from "../utils/analyticsHelpers";

describe("Analytics Aggregation & Telemetry Helpers", () => {
  it("computes empty and populated p50/p95 latency distributions accurately", () => {
    expect(summarizeDistribution([])).toEqual({
      count: 0,
      min: 0,
      p50: 0,
      p95: 0,
      max: 0,
      mean: 0,
    });

    const stats = summarizeDistribution([10, 20, 30, 40, 50, 60, 70, 80, 90, 100]);
    expect(stats.count).toBe(10);
    expect(stats.min).toBe(10);
    expect(stats.p50).toBe(50);
    expect(stats.p95).toBe(100);
    expect(stats.mean).toBe(55);
  });

  it("calculates DSO safely with zero guards", () => {
    expect(computeDaysSalesOutstanding(0, 50000, 30)).toBe(0);
    expect(computeDaysSalesOutstanding(25000, 0, 30)).toBe(0);
    expect(computeDaysSalesOutstanding(30000, 90000, 30)).toBe(10);
  });

  it("classifies bed efficiency bands across underutilized, optimal, and strained capacity", () => {
    expect(computeBedEfficiencyIndex(20, 0, 5)).toEqual({
      occupancyPct: 0,
      turnoverRate: 0,
      utilizationBand: "UNDERUTILIZED",
    });
    expect(computeBedEfficiencyIndex(40, 100, 25).utilizationBand).toBe("UNDERUTILIZED");
    expect(computeBedEfficiencyIndex(75, 100, 45).utilizationBand).toBe("OPTIMAL");
    expect(computeBedEfficiencyIndex(94, 100, 30).utilizationBand).toBe("STRAINED");
  });

  it("normalizes sparse chart series safely", () => {
    const out = normalizeTrendSeries(
      [
        { day: "Mon", admissions: 14, discharges: null },
        { day: "Tue", admissions: "bad", discharges: 11 },
      ],
      "day",
      ["admissions", "discharges"]
    );
    expect(out).toEqual([
      { label: "Mon", admissions: 14, discharges: 0 },
      { label: "Tue", admissions: 0, discharges: 11 },
    ]);
  });
});

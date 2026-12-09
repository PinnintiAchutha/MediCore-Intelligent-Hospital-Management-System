/**
 * Pure analytics aggregation and statistical helper utilities for MediCore dashboards.
 */

export interface LatencyDistribution {
  count: number;
  min: number;
  p50: number;
  p95: number;
  max: number;
  mean: number;
}

/**
 * Compute percentile distribution metrics (p50, p95, min, max, mean) cleanly.
 */
export function summarizeDistribution(values: number[]): LatencyDistribution {
  const clean = values.filter((v) => Number.isFinite(v)).sort((a, b) => a - b);
  if (clean.length === 0) {
    return { count: 0, min: 0, p50: 0, p95: 0, max: 0, mean: 0 };
  }
  const sum = clean.reduce((acc, v) => acc + v, 0);
  const percentile = (p: number) => {
    const idx = Math.min(clean.length - 1, Math.max(0, Math.ceil((p / 100) * clean.length) - 1));
    return Math.round(clean[idx] * 100) / 100;
  };
  return {
    count: clean.length,
    min: Math.round(clean[0] * 100) / 100,
    p50: percentile(50),
    p95: percentile(95),
    max: Math.round(clean[clean.length - 1] * 100) / 100,
    mean: Math.round((sum / clean.length) * 100) / 100,
  };
}

/**
 * Compute revenue cycle Days Sales Outstanding (DSO) over a lookback period.
 */
export function computeDaysSalesOutstanding(
  accountsReceivable: number,
  totalCreditBilled: number,
  periodDays = 30
): number {
  if (accountsReceivable <= 0 || totalCreditBilled <= 0 || periodDays <= 0) {
    return 0;
  }
  return Math.round(((accountsReceivable / totalCreditBilled) * periodDays) * 10) / 10;
}

/**
 * Compute bed utilization efficiency index combining occupancy % and turnover rate.
 */
export function computeBedEfficiencyIndex(
  occupiedBeds: number,
  totalBeds: number,
  dischargesInPeriod: number
): { occupancyPct: number; turnoverRate: number; utilizationBand: "UNDERUTILIZED" | "OPTIMAL" | "STRAINED" } {
  if (totalBeds <= 0) {
    return { occupancyPct: 0, turnoverRate: 0, utilizationBand: "UNDERUTILIZED" };
  }
  const occupancyPct = Math.round((occupiedBeds / totalBeds) * 1000) / 10;
  const turnoverRate = Math.round((dischargesInPeriod / totalBeds) * 100) / 100;
  let utilizationBand: "UNDERUTILIZED" | "OPTIMAL" | "STRAINED" = "OPTIMAL";
  if (occupancyPct < 55) utilizationBand = "UNDERUTILIZED";
  else if (occupancyPct >= 88) utilizationBand = "STRAINED";
  return { occupancyPct, turnoverRate, utilizationBand };
}

/**
 * Normalize sparse time-series points and fill missing numeric metrics with zero.
 */
export function normalizeTrendSeries<T extends Record<string, unknown>>(
  rows: T[],
  labelKey: keyof T,
  metricKeys: Array<keyof T>
): Array<Record<string, string | number>> {
  return rows.map((row) => {
    const normalized: Record<string, string | number> = {
      label: String(row[labelKey] ?? ""),
    };
    for (const k of metricKeys) {
      const val = Number(row[k] ?? 0);
      normalized[String(k)] = Number.isFinite(val) ? val : 0;
    }
    return normalized;
  });
}

/** Formatting utilities for MediCore clinical and financial UI. */

export function formatCurrency(amount: number | string | null | undefined, currency = "$"): string {
  const num = Number(amount ?? 0);
  if (Number.isNaN(num)) return `${currency}0.00`;
  return `${currency}${num.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toLocaleString();
}

export function classifyBmi(bmi: number | string | null | undefined): string {
  const val = Number(bmi ?? 0);
  if (!val || Number.isNaN(val)) return "N/A";
  if (val < 18.5) return "Underweight";
  if (val < 25) return "Normal";
  if (val < 30) return "Overweight";
  return "Obese";
}

export function classifyBloodPressure(systolic?: number, diastolic?: number): string {
  if (!systolic || !diastolic) return "N/A";
  if (systolic >= 140 || diastolic >= 90) return "Hypertensive";
  if (systolic < 90 || diastolic < 60) return "Hypotensive";
  return "Normal";
}

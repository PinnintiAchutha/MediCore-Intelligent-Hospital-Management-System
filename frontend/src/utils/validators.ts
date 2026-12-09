/** Client-side input validation helpers for MediCore clinical and financial forms. */

export function isValidEmail(email: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim());
}

export function isValidPhone(phone: string): boolean {
  return /^[+\d][\d\s\-()]{6,20}$/.test(phone.trim());
}

export function isPositiveAmount(value: number | string): boolean {
  const n = Number(value);
  return Number.isFinite(n) && n > 0;
}

export function isNonNegativeInteger(value: number | string): boolean {
  const n = Number(value);
  return Number.isInteger(n) && n >= 0;
}

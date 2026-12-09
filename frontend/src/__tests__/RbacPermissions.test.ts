import { describe, expect, it } from "vitest";
import {
  canAccessRoute,
  canMutateRoute,
  formatRoleDisplayName,
  getAccessibleRoutesForRole,
} from "../utils/rbacPermissions";
import type { UserRole } from "../types";

const ALL_ROLES: UserRole[] = [
  "super_admin",
  "hospital_admin",
  "doctor",
  "nurse",
  "receptionist",
  "pharmacist",
  "lab_tech",
  "accountant",
  "hr_manager",
  "patient",
];

describe("Client RBAC Policy & Route Access Guards", () => {
  it("denies undefined role across protected routes", () => {
    expect(canAccessRoute(undefined, "/patients")).toBe(false);
    expect(canMutateRoute(undefined, "/billing")).toBe(false);
    expect(getAccessibleRoutesForRole(undefined)).toEqual([]);
  });

  it("enforces admin-only boundaries for security and RBAC matrix", () => {
    expect(canAccessRoute("super_admin", "/admin/security")).toBe(true);
    expect(canAccessRoute("hospital_admin", "/admin/rbac-matrix")).toBe(true);
    expect(canAccessRoute("doctor", "/admin/security")).toBe(false);
    expect(canAccessRoute("patient", "/admin/rbac-matrix")).toBe(false);
  });

  it("separates clinical write privileges from read-only roles", () => {
    expect(canMutateRoute("doctor", "/emr")).toBe(true);
    expect(canMutateRoute("nurse", "/emr")).toBe(true);
    expect(canMutateRoute("patient", "/emr")).toBe(false);
    expect(canAccessRoute("patient", "/emr")).toBe(true);

    expect(canMutateRoute("pharmacist", "/pharmacy")).toBe(true);
    expect(canMutateRoute("nurse", "/pharmacy")).toBe(false);

    expect(canMutateRoute("accountant", "/billing")).toBe(true);
    expect(canMutateRoute("patient", "/billing")).toBe(false);
  });

  it("returns readable display labels for all 10 MediCore roles", () => {
    for (const role of ALL_ROLES) {
      expect(formatRoleDisplayName(role).length).toBeGreaterThan(5);
      expect(getAccessibleRoutesForRole(role).length).toBeGreaterThanOrEqual(2);
    }
  });
});

import type { UserRole } from "../types";

export interface RoleRoutePolicy {
  path: string;
  label: string;
  readRoles: UserRole[];
  writeRoles: UserRole[];
}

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

export const CLIENT_ROUTE_POLICIES: RoleRoutePolicy[] = [
  { path: "/dashboard", label: "Dashboard", readRoles: ALL_ROLES, writeRoles: [] },
  {
    path: "/patients",
    label: "Patients",
    readRoles: ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist", "patient"],
    writeRoles: ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist"],
  },
  {
    path: "/emr",
    label: "EMR & Vitals",
    readRoles: ["super_admin", "hospital_admin", "doctor", "nurse", "patient"],
    writeRoles: ["super_admin", "hospital_admin", "doctor", "nurse"],
  },
  {
    path: "/doctors",
    label: "Doctors",
    readRoles: ["super_admin", "hospital_admin", "doctor", "receptionist", "nurse"],
    writeRoles: ["super_admin", "hospital_admin", "doctor"],
  },
  {
    path: "/appointments",
    label: "Appointments",
    readRoles: ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist", "patient"],
    writeRoles: ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist", "patient"],
  },
  {
    path: "/pharmacy",
    label: "Pharmacy",
    readRoles: ["super_admin", "hospital_admin", "pharmacist", "doctor", "nurse", "patient"],
    writeRoles: ["super_admin", "hospital_admin", "pharmacist", "doctor"],
  },
  {
    path: "/laboratory",
    label: "Laboratory",
    readRoles: ["super_admin", "hospital_admin", "lab_tech", "doctor", "nurse", "patient"],
    writeRoles: ["super_admin", "hospital_admin", "lab_tech", "doctor"],
  },
  {
    path: "/radiology",
    label: "Radiology",
    readRoles: ["super_admin", "hospital_admin", "lab_tech", "doctor", "nurse", "patient"],
    writeRoles: ["super_admin", "hospital_admin", "lab_tech", "doctor"],
  },
  {
    path: "/billing",
    label: "Billing",
    readRoles: ["super_admin", "hospital_admin", "accountant", "receptionist", "patient"],
    writeRoles: ["super_admin", "hospital_admin", "accountant", "receptionist"],
  },
  {
    path: "/inventory",
    label: "Inventory",
    readRoles: ["super_admin", "hospital_admin", "pharmacist", "accountant", "hr_manager"],
    writeRoles: ["super_admin", "hospital_admin", "pharmacist"],
  },
  {
    path: "/hr",
    label: "HR & Payroll",
    readRoles: ["super_admin", "hospital_admin", "hr_manager", "accountant"],
    writeRoles: ["super_admin", "hospital_admin", "hr_manager"],
  },
  {
    path: "/admin/security",
    label: "Audit & Security",
    readRoles: ["super_admin", "hospital_admin"],
    writeRoles: ["super_admin", "hospital_admin"],
  },
  {
    path: "/admin/rbac-matrix",
    label: "RBAC Matrix",
    readRoles: ["super_admin", "hospital_admin"],
    writeRoles: ["super_admin", "hospital_admin"],
  },
];

export function canAccessRoute(role: UserRole | undefined, routePath: string): boolean {
  if (!role) return false;
  const policy = CLIENT_ROUTE_POLICIES.find((p) => routePath.startsWith(p.path));
  if (!policy) return true;
  return policy.readRoles.includes(role);
}

export function canMutateRoute(role: UserRole | undefined, routePath: string): boolean {
  if (!role) return false;
  const policy = CLIENT_ROUTE_POLICIES.find((p) => routePath.startsWith(p.path));
  if (!policy) return false;
  return policy.writeRoles.includes(role);
}

export function getAccessibleRoutesForRole(role: UserRole | undefined): RoleRoutePolicy[] {
  if (!role) return [];
  return CLIENT_ROUTE_POLICIES.filter((p) => p.readRoles.includes(role));
}

export function formatRoleDisplayName(role: UserRole): string {
  const labels: Record<UserRole, string> = {
    super_admin: "Super Administrator",
    hospital_admin: "Hospital Administrator",
    doctor: "Attending Physician",
    nurse: "Registered Nurse",
    receptionist: "Front Desk Coordinator",
    pharmacist: "Clinical Pharmacist",
    lab_tech: "Laboratory Technologist",
    accountant: "Finance & Billing Officer",
    hr_manager: "HR & Payroll Manager",
    patient: "Patient Portal Member",
  };
  return labels[role] ?? role;
}

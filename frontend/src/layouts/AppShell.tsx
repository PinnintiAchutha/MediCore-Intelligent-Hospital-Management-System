import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  BedDouble,
  Brain,
  Building2,
  CalendarClock,
  ClipboardList,
  CreditCard,
  FileText,
  FlaskConical,
  HeartPulse,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  Pill,
  Scan,
  ShieldAlert,
  Stethoscope,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../auth/AuthContext";
import { NotificationBell } from "../components/NotificationBell";
import type { UserRole } from "../types";

interface NavItem {
  label: string;
  to: string;
  icon: React.ReactNode;
  roles?: UserRole[];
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

const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", to: "/dashboard", icon: <LayoutDashboard className="h-4 w-4" />, roles: ALL_ROLES },
  {
    label: "Patients & Portal",
    to: "/patients",
    icon: <Users className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist", "patient"],
  },
  {
    label: "EMR & Vitals",
    to: "/emr",
    icon: <FileText className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "nurse", "patient"],
  },
  {
    label: "Doctors & Schedules",
    to: "/doctors",
    icon: <Stethoscope className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "receptionist", "nurse"],
  },
  {
    label: "Appointments & Queue",
    to: "/appointments",
    icon: <CalendarClock className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist", "patient"],
  },
  {
    label: "OPD & IPD Encounters",
    to: "/encounters",
    icon: <ClipboardList className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist"],
  },
  {
    label: "Emergency & Triage",
    to: "/emergency",
    icon: <HeartPulse className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist"],
  },
  {
    label: "Wards, Beds & Nursing",
    to: "/wards-nursing",
    icon: <BedDouble className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "nurse"],
  },
  {
    label: "Visual Bed Board",
    to: "/bed-board",
    icon: <BedDouble className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist"],
  },
  {
    label: "Operation Theatre",
    to: "/surgery",
    icon: <Activity className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "nurse"],
  },
  {
    label: "Pharmacy & Rx",
    to: "/pharmacy",
    icon: <Pill className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "pharmacist", "doctor", "nurse", "patient"],
  },
  {
    label: "Laboratory",
    to: "/laboratory",
    icon: <FlaskConical className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "lab_tech", "doctor", "nurse", "patient"],
  },
  {
    label: "Radiology & Imaging",
    to: "/radiology",
    icon: <Scan className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "lab_tech", "doctor", "nurse", "patient"],
  },
  {
    label: "Billing & Insurance",
    to: "/billing",
    icon: <CreditCard className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "accountant", "receptionist", "patient"],
  },
  {
    label: "Inventory & Procurement",
    to: "/inventory",
    icon: <Package className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "pharmacist", "accountant", "hr_manager"],
  },
  {
    label: "HR, Shifts & Payroll",
    to: "/hr",
    icon: <Users className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "hr_manager", "accountant"],
  },
  {
    label: "Shift Roster Board",
    to: "/shift-roster",
    icon: <CalendarClock className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "hr_manager", "doctor", "nurse"],
  },
  {
    label: "Doctor Slot Builder",
    to: "/doctor-schedules",
    icon: <CalendarClock className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "receptionist"],
  },
  {
    label: "AI Intelligence & OCR",
    to: "/ai-intelligence",
    icon: <Brain className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "nurse", "pharmacist", "receptionist"],
  },
  {
    label: "Reports & Analytics",
    to: "/reports",
    icon: <FileText className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "accountant", "doctor", "pharmacist", "hr_manager"],
  },
  {
    label: "Executive Telemetry",
    to: "/executive-telemetry",
    icon: <Activity className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "accountant"],
  },
  {
    label: "Patient Flow Funnel",
    to: "/patient-flow",
    icon: <Activity className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "nurse"],
  },
  {
    label: "Clinical Calculators",
    to: "/clinical-calculators",
    icon: <HeartPulse className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "nurse", "pharmacist"],
  },
  {
    label: "Clinical Cohorts & Surge",
    to: "/cohort-analytics",
    icon: <Activity className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "nurse"],
  },
  {
    label: "Triage Acuity Board",
    to: "/triage-console",
    icon: <HeartPulse className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "nurse"],
  },
  {
    label: "IPD Round & Discharge",
    to: "/ipd-chart",
    icon: <BedDouble className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor", "nurse"],
  },
  {
    label: "Lab & Imaging Desk",
    to: "/lab-imaging-workbench",
    icon: <FlaskConical className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "lab_tech", "doctor", "nurse"],
  },
  {
    label: "Insurance Claims",
    to: "/insurance-claims",
    icon: <CreditCard className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "accountant"],
  },
  {
    label: "Receivables Aging",
    to: "/receivables-aging",
    icon: <CreditCard className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "accountant"],
  },
  {
    label: "Procurement & POs",
    to: "/procurement",
    icon: <Package className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "pharmacist", "accountant", "hr_manager"],
  },
  {
    label: "Payroll & Payslips",
    to: "/payroll-console",
    icon: <CreditCard className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "hr_manager", "accountant"],
  },
  {
    label: "Notifications Center",
    to: "/notifications",
    icon: <ShieldAlert className="h-4 w-4" />,
    roles: ALL_ROLES,
  },
  {
    label: "Pharmacy ABC/VED",
    to: "/pharmacy-abc",
    icon: <Pill className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "pharmacist"],
  },
  {
    label: "Doctor Portal",
    to: "/portal/doctor",
    icon: <Stethoscope className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "doctor"],
  },
  {
    label: "Patient Portal",
    to: "/portal/patient",
    icon: <Users className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin", "patient"],
  },
  {
    label: "Profile & MFA",
    to: "/profile",
    icon: <ShieldAlert className="h-4 w-4" />,
    roles: ALL_ROLES,
  },
  {
    label: "Hospitals & Config",
    to: "/admin/hospitals",
    icon: <Building2 className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin"],
  },
  {
    label: "System & RBAC Settings",
    to: "/admin/settings",
    icon: <Building2 className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin"],
  },
  {
    label: "RBAC Capability Matrix",
    to: "/admin/rbac-matrix",
    icon: <ShieldAlert className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin"],
  },
  {
    label: "Audit & Security",
    to: "/admin/security",
    icon: <ShieldAlert className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin"],
  },
  {
    label: "Data Integrity Audit",
    to: "/admin/integrity",
    icon: <ShieldAlert className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin"],
  },
  {
    label: "Privacy Readiness",
    to: "/admin/compliance",
    icon: <ShieldAlert className="h-4 w-4" />,
    roles: ["super_admin", "hospital_admin"],
  },
];

export const AppShell: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const visibleNav = NAV_ITEMS.filter(
    (item) => !item.roles || (user && item.roles.includes(user.role))
  );

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-slate-900 text-slate-100 transition-transform lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-800 px-5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-medicore-500 font-bold text-white">
              M+
            </div>
            <div>
              <div className="text-sm font-bold tracking-wide text-white">MediCore HMS</div>
              <div className="text-[10px] uppercase tracking-wider text-slate-400">
                Enterprise Clinical OS
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            className="rounded p-1 text-slate-400 hover:text-white lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {visibleNav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${
                  isActive
                    ? "bg-medicore-600 text-white shadow-sm"
                    : "text-slate-300 hover:bg-slate-800 hover:text-white"
                }`
              }
            >
              {item.icon}
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-slate-800 p-4">
          <div className="mb-3 rounded-lg bg-slate-800/80 p-3">
            <div className="truncate text-xs font-semibold text-white">{user?.full_name}</div>
            <div className="truncate text-[11px] text-slate-400">{user?.email}</div>
            <div className="mt-1 inline-block rounded bg-medicore-500/20 px-2 py-0.5 text-[10px] font-semibold uppercase text-medicore-100">
              {user?.role.replace(/_/g, " ")}
            </div>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-700 px-3 py-2 text-xs font-medium text-slate-300 hover:bg-slate-800 hover:text-white"
          >
            <LogOut className="h-4 w-4" /> Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-white px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border border-slate-200 p-2 text-slate-600 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <h1 className="text-sm font-semibold text-slate-900 sm:text-base">
                {user?.hospital_name || "MediCore Multi-Hospital Network"}
              </h1>
              <p className="text-xs text-slate-500">
                Role: {user?.role.replace(/_/g, " ").toUpperCase()}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <NotificationBell />
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
};

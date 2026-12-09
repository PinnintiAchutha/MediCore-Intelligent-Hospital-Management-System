import React, { useCallback, useEffect, useState } from "react";
import { Activity, BedDouble, CreditCard, Download, ShieldAlert, Users } from "lucide-react";
import { api } from "../../api/client";
import { useAuth } from "../../auth/AuthContext";
import { StatCard } from "../../components/StatCard";
import type { DashboardResponse, UserRole } from "../../types";
import { AccountantDashboard } from "./roles/AccountantDashboard";
import { DoctorDashboard } from "./roles/DoctorDashboard";
import { HospitalAdminDashboard } from "./roles/HospitalAdminDashboard";
import { HrDashboard } from "./roles/HrDashboard";
import { LabTechDashboard } from "./roles/LabTechDashboard";
import { NurseDashboard } from "./roles/NurseDashboard";
import { PatientDashboard } from "./roles/PatientDashboard";
import { PharmacistDashboard } from "./roles/PharmacistDashboard";
import { ReceptionistDashboard } from "./roles/ReceptionistDashboard";
import { SuperAdminDashboard } from "./roles/SuperAdminDashboard";
import { downloadCsvReport } from "./roles/dashboardUtils";

const ROLE_TITLES: Record<UserRole, { title: string; subtitle: string }> = {
  super_admin: {
    title: "Super Admin Multi-Hospital Command Center",
    subtitle: "Network-wide clinical capacity, financial health, and security telemetry",
  },
  hospital_admin: {
    title: "Hospital Administration Dashboard",
    subtitle: "Facility occupancy, department throughput, revenue, and operational alerts",
  },
  doctor: {
    title: "Doctor Clinical Workspace",
    subtitle: "OPD queue, active IPD rounds, pending diagnostics, and surgery schedule",
  },
  nurse: {
    title: "Nursing Station & Ward Operations",
    subtitle: "Bed occupancy, medication administration schedule, and triage priorities",
  },
  receptionist: {
    title: "Front Desk & Patient Flow Hub",
    subtitle: "Registrations, scheduled appointments, check-in queue, and counter billing",
  },
  pharmacist: {
    title: "Pharmacy & Medication Inventory Console",
    subtitle: "Pending prescriptions, dispensing throughput, and low-stock/expiry alerts",
  },
  lab_tech: {
    title: "Laboratory & Diagnostic Imaging Bench",
    subtitle: "Pending specimen collections, STAT lab orders, and radiology queue",
  },
  accountant: {
    title: "Revenue Cycle & Financial Control Center",
    subtitle: "Billed vs collected revenue, outstanding receivables, and insurance claims",
  },
  hr_manager: {
    title: "Workforce, Attendance & Payroll Hub",
    subtitle: "Active hospital staff, shift coverage, attendance, and monthly payroll",
  },
  patient: {
    title: "Patient Health Portal",
    subtitle: "Your upcoming appointments, recent vitals, prescriptions, lab reports, and bills",
  },
};

const ACCENTS: Array<"blue" | "teal" | "emerald" | "amber" | "rose"> = ["blue", "teal", "emerald", "amber", "rose"];
const ICONS = [
  <Users className="h-5 w-5" key="u" />,
  <BedDouble className="h-5 w-5" key="b" />,
  <CreditCard className="h-5 w-5" key="c" />,
  <Activity className="h-5 w-5" key="a" />,
  <ShieldAlert className="h-5 w-5" key="s" />,
];

export const RoleDashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [selectedHospitalId, setSelectedHospitalId] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<DashboardResponse>(
        "/analytics/dashboard/",
        selectedHospitalId ? { params: { hospital: selectedHospitalId } } : undefined
      );
      setData(res.data);
    } catch {
      setError("Failed to load live dashboard metrics from backend.");
    } finally {
      setLoading(false);
    }
  }, [selectedHospitalId]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const activeRole: UserRole = user?.role || "hospital_admin";
  const roleMeta = ROLE_TITLES[activeRole];

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-16 animate-pulse rounded-xl bg-slate-200" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 animate-pulse rounded-xl bg-slate-200" />
          ))}
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-rose-800">
        <p className="font-semibold">{error || "Dashboard unavailable"}</p>
        <button
          type="button"
          onClick={loadDashboard}
          className="mt-3 rounded-lg bg-rose-700 px-4 py-2 text-xs font-semibold text-white"
        >
          Retry
        </button>
      </div>
    );
  }

  const renderRoleView = () => {
    switch (activeRole) {
      case "super_admin":
        return (
          <SuperAdminDashboard
            dashboardData={data}
            selectedHospitalId={selectedHospitalId}
            onHospitalChange={setSelectedHospitalId}
            onRefresh={loadDashboard}
          />
        );
      case "hospital_admin":
        return <HospitalAdminDashboard dashboardData={data} onRefresh={loadDashboard} />;
      case "doctor":
        return <DoctorDashboard dashboardData={data} onRefresh={loadDashboard} />;
      case "nurse":
        return <NurseDashboard dashboardData={data} onRefresh={loadDashboard} />;
      case "receptionist":
        return <ReceptionistDashboard dashboardData={data} onRefresh={loadDashboard} />;
      case "pharmacist":
        return <PharmacistDashboard dashboardData={data} onRefresh={loadDashboard} />;
      case "lab_tech":
        return <LabTechDashboard dashboardData={data} onRefresh={loadDashboard} />;
      case "accountant":
        return <AccountantDashboard dashboardData={data} onRefresh={loadDashboard} />;
      case "hr_manager":
        return <HrDashboard dashboardData={data} onRefresh={loadDashboard} />;
      case "patient":
        return <PatientDashboard dashboardData={data} onRefresh={loadDashboard} />;
      default:
        return <HospitalAdminDashboard dashboardData={data} onRefresh={loadDashboard} />;
    }
  };

  return (
    <div className="space-y-6">
      {/* Shared Role Header */}
      <div className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold text-slate-900">{roleMeta.title}</h2>
          <p className="text-sm text-slate-500">{roleMeta.subtitle}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={loadDashboard}
            className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Refresh Live Data
          </button>
          {activeRole !== "patient" && activeRole !== "accountant" && activeRole !== "hr_manager" && (
            <button
              type="button"
              onClick={() => downloadCsvReport("clinical").catch(() => undefined)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-medicore-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-medicore-700"
            >
              <Download className="h-3.5 w-3.5" /> Export Clinical CSV
            </button>
          )}
        </div>
      </div>

      {/* Shared Live Analytics KPIs */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {data.kpi_cards.map((card, idx) => {
          const displayVal =
            card.unit === "currency"
              ? `$${Number(card.value).toLocaleString()}`
              : card.unit === "percent"
                ? `${card.value}%`
                : card.value;
          return (
            <StatCard
              key={card.key}
              title={card.label}
              value={displayVal}
              subtitle={card.category?.toUpperCase()}
              accent={ACCENTS[idx % ACCENTS.length]}
              icon={ICONS[idx % ICONS.length]}
            />
          );
        })}
      </div>

      {/* Specialized Role-Specific Workspace */}
      {renderRoleView()}
    </div>
  );
};

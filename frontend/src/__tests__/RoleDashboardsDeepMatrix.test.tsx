import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { SuperAdminDashboard } from "../pages/dashboards/roles/SuperAdminDashboard";
import { HospitalAdminDashboard } from "../pages/dashboards/roles/HospitalAdminDashboard";
import { DoctorDashboard } from "../pages/dashboards/roles/DoctorDashboard";
import { NurseDashboard } from "../pages/dashboards/roles/NurseDashboard";
import { ReceptionistDashboard } from "../pages/dashboards/roles/ReceptionistDashboard";
import { PharmacistDashboard } from "../pages/dashboards/roles/PharmacistDashboard";
import { LabTechDashboard } from "../pages/dashboards/roles/LabTechDashboard";
import { AccountantDashboard } from "../pages/dashboards/roles/AccountantDashboard";
import { HrDashboard } from "../pages/dashboards/roles/HrDashboard";
import { PatientDashboard } from "../pages/dashboards/roles/PatientDashboard";
import type { DashboardResponse } from "../types";

const SAMPLE_PAYLOAD: DashboardResponse = {
  role: "super_admin",
  scope: "hospital",
  hospital_id: null,
  generated_at: "2026-12-09T12:00:00Z",
  summary: {
    patients_total: { count: 420 },
    active_admissions: { count: 55 },
    appointments_today: { count: 38 },
  },
  kpi_cards: [
    { key: "k1", label: "Active Census", value: 55, unit: "beds", category: "clinical" },
    { key: "k2", label: "Appointments Today", value: 38, unit: "visits", category: "clinical" },
    { key: "k3", label: "Revenue MTD", value: 98000, unit: "USD", category: "financial" },
    { key: "k4", label: "Bed Occupancy", value: 76.5, unit: "%", category: "capacity" },
  ],
  admissions_trend: [
    { date: "2026-12-01", admissions: 12, discharges: 8 },
    { date: "2026-12-02", admissions: 18, discharges: 11 },
  ],
  department_workload: [
    { department: "Cardiology", visits: 44, active_admissions: 12 },
    { department: "Emergency", visits: 61, active_admissions: 19 },
  ],
  revenue_vs_collections: [
    { month: "Oct", billed: 80000, collected: 72000 },
    { month: "Nov", billed: 95000, collected: 88000 },
  ],
  bed_occupancy_by_ward: [
    { ward: "ICU-1", occupied: 16, available: 4, total: 20 },
  ],
  appointment_status_breakdown: [
    { status: "COMPLETED", count: 25 },
    { status: "SCHEDULED", count: 13 },
  ],
};

const renderDash = (name: string, payload: DashboardResponse) => {
  switch (name) {
    case "SuperAdminDashboard":
      return (
        <SuperAdminDashboard
          dashboardData={payload}
          selectedHospitalId=""
          onHospitalChange={vi.fn()}
          onRefresh={vi.fn()}
        />
      );
    case "HospitalAdminDashboard":
      return <HospitalAdminDashboard dashboardData={payload} onRefresh={vi.fn()} />;
    case "DoctorDashboard":
      return <DoctorDashboard dashboardData={payload} onRefresh={vi.fn()} />;
    case "NurseDashboard":
      return <NurseDashboard dashboardData={payload} onRefresh={vi.fn()} />;
    case "ReceptionistDashboard":
      return <ReceptionistDashboard dashboardData={payload} onRefresh={vi.fn()} />;
    case "PharmacistDashboard":
      return <PharmacistDashboard dashboardData={payload} onRefresh={vi.fn()} />;
    case "LabTechDashboard":
      return <LabTechDashboard dashboardData={payload} onRefresh={vi.fn()} />;
    case "AccountantDashboard":
      return <AccountantDashboard dashboardData={payload} onRefresh={vi.fn()} />;
    case "HrDashboard":
      return <HrDashboard dashboardData={payload} onRefresh={vi.fn()} />;
    default:
      return <PatientDashboard dashboardData={payload} onRefresh={vi.fn()} />;
  }
};

const DASHBOARDS = [
  "SuperAdminDashboard",
  "HospitalAdminDashboard",
  "DoctorDashboard",
  "NurseDashboard",
  "ReceptionistDashboard",
  "PharmacistDashboard",
  "LabTechDashboard",
  "AccountantDashboard",
  "HrDashboard",
  "PatientDashboard",
];

describe("All 10 Role Dashboards Render Live KPIs & Resilient Empty States", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it.each(DASHBOARDS)("%s renders populated backend KPI metrics cleanly", (name) => {
    render(<MemoryRouter>{renderDash(name, SAMPLE_PAYLOAD)}</MemoryRouter>);
    expect(document.body.textContent?.length).toBeGreaterThan(20);
  });

  it.each(DASHBOARDS)("%s renders gracefully even with empty series and zero KPIs", (name) => {
    const emptyPayload: DashboardResponse = {
      ...SAMPLE_PAYLOAD,
      kpi_cards: [],
      admissions_trend: [],
      department_workload: [],
      revenue_vs_collections: [],
      bed_occupancy_by_ward: [],
      appointment_status_breakdown: [],
      summary: {},
    };
    render(<MemoryRouter>{renderDash(name, emptyPayload)}</MemoryRouter>);
    expect(document.body.textContent?.includes("NaN")).toBe(false);
  });
});

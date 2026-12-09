import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { AppShell } from "../layouts/AppShell";
import { RoleDashboardPage } from "../pages/dashboards/RoleDashboardPage";
import { AuthProvider } from "../auth/AuthContext";
import { api } from "../api/client";
import type { UserRole } from "../types";

vi.mock("../api/client", () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
  },
  aiApi: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

const ALL_ROLES: Array<{ role: UserRole; expectedHeading: RegExp }> = [
  { role: "super_admin", expectedHeading: /Super Admin Multi-Hospital Command Center/i },
  { role: "hospital_admin", expectedHeading: /Hospital Administration Dashboard/i },
  { role: "doctor", expectedHeading: /Doctor Clinical Workspace/i },
  { role: "nurse", expectedHeading: /Nursing Station & Ward Operations/i },
  { role: "receptionist", expectedHeading: /Front Desk & Patient Flow Hub/i },
  { role: "pharmacist", expectedHeading: /Pharmacy & Medication Inventory Console/i },
  { role: "lab_tech", expectedHeading: /Laboratory & Diagnostic Imaging Bench/i },
  { role: "accountant", expectedHeading: /Revenue Cycle & Financial Control Center/i },
  { role: "hr_manager", expectedHeading: /Workforce, Attendance & Payroll Hub/i },
  { role: "patient", expectedHeading: /Patient Health Portal/i },
];

describe("MediCore Role Dashboards & Navigation", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it.each(ALL_ROLES)(
    "renders live dashboard heading and KPIs for role: $role",
    async ({ role, expectedHeading }) => {
      const mockUser = {
        id: "u1",
        email: `${role}@medicore.local`,
        username: role,
        first_name: "Test",
        last_name: "User",
        full_name: "Test User",
        role,
        hospital: "h1",
        hospital_name: "Metro General Hospital",
        mfa_enabled: false,
        is_active: true,
      };
      localStorage.setItem("medicore_access", "fake-jwt");
      localStorage.setItem("medicore_user", JSON.stringify(mockUser));

      vi.mocked(api.get).mockImplementation((url: string) => {
        if (url === "/auth/me/") {
          return Promise.resolve({ data: mockUser });
        }
        if (url.includes("/analytics/dashboard/")) {
          return Promise.resolve({
            data: {
              role,
              scope: "hospital",
              hospital_id: "h1",
              generated_at: "2026-12-09T00:00:00Z",
              kpi_cards: [
                { key: "k1", label: "Active Metric", value: 42, unit: "count", category: "clinical" },
              ],
              summary: {},
              admissions_trend: [],
              department_workload: [],
              revenue_vs_collections: [],
              bed_occupancy_by_ward: [],
              appointment_status_breakdown: [],
            },
          });
        }
        return Promise.resolve({ data: { unread_count: 0, results: [] } });
      });

      render(
        <AuthProvider>
          <MemoryRouter initialEntries={["/dashboard"]}>
            <Routes>
              <Route path="/" element={<AppShell />}>
                <Route path="dashboard" element={<RoleDashboardPage />} />
              </Route>
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      );

      await waitFor(() => {
        expect(screen.getByText(expectedHeading)).toBeInTheDocument();
        expect(screen.getByText("Active Metric")).toBeInTheDocument();
      });
    }
  );
});

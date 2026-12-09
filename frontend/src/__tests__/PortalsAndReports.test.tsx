import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { api } from "../api/client";
import { AuthProvider } from "../auth/AuthContext";
import { PatientPortalPage } from "../pages/portals/PatientPortalPage";
import { DoctorPortalPage } from "../pages/portals/DoctorPortalPage";
import { AnalyticsReportsPage } from "../pages/intelligence/AnalyticsReportsPage";
import { ProfileSecurityPage } from "../pages/auth/ProfileSecurityPage";

vi.mock("../api/client", () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
    interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
  },
  aiApi: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

describe("MediCore Portals, Reporting & Profile Pages", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
  });

  it("renders PatientPortalPage with patient summary KPIs", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        patient: { mrn: "MRN-9001", first_name: "Asha", last_name: "Rao" },
        upcoming_appointments: [{ id: "a1", appointment_number: "APT-1", scheduled_date: "2026-12-10", scheduled_time: "09:00", visit_type: "CONSULTATION", status: "SCHEDULED" }],
        active_prescriptions: [],
        lab_orders: [],
        recent_vitals: [],
        invoices: [],
        unpaid_invoices_count: 1,
      },
    });
    render(
      <MemoryRouter>
        <PatientPortalPage />
      </MemoryRouter>
    );
    await waitFor(() => {
      expect(screen.getByText("Patient Self-Service Health Portal")).toBeInTheDocument();
      expect(screen.getByText(/MRN-9001/)).toBeInTheDocument();
      expect(screen.getByText("APT-1")).toBeInTheDocument();
    });
  });

  it("renders DoctorPortalPage with consultation queue and SOAP action", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        counts: { appointments_today: 4, active_ipd: 2, upcoming_surgeries: 1, opd_today: 3 },
        results: [],
      },
    });
    render(
      <MemoryRouter>
        <DoctorPortalPage />
      </MemoryRouter>
    );
    await waitFor(() => {
      expect(screen.getByText("Doctor Clinical Portal")).toBeInTheDocument();
      expect(screen.getByText("Write SOAP Note")).toBeInTheDocument();
    });
  });

  it("renders AnalyticsReportsPage with security posture scorecard", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("posture")) {
        return Promise.resolve({
          data: { score: 92, grade: "A", mfa_adoption_pct: 60, total_audit_events: 150 },
        });
      }
      return Promise.resolve({ data: { results: [] } });
    });
    render(
      <MemoryRouter>
        <AnalyticsReportsPage />
      </MemoryRouter>
    );
    await waitFor(() => {
      expect(screen.getByText("Executive Reporting, CSV Exports & AI Audit History")).toBeInTheDocument();
      expect(screen.getByText("92/100 (Grade A)")).toBeInTheDocument();
    });
  });

  it("renders ProfileSecurityPage with MFA and password controls", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: { results: [] } });
    render(
      <AuthProvider>
        <MemoryRouter>
          <ProfileSecurityPage />
        </MemoryRouter>
      </AuthProvider>
    );
    await waitFor(() => {
      expect(screen.getByText("Account Profile, MFA & Session Security")).toBeInTheDocument();
      expect(screen.getByText("Generate MFA Secret")).toBeInTheDocument();
    });
  });
});

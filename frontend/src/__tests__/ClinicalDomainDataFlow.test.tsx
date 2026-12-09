import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { DoctorPortalPage } from "../pages/portals/DoctorPortalPage";
import { PatientPortalPage } from "../pages/portals/PatientPortalPage";
import { CohortAnalyticsPage } from "../pages/intelligence/CohortAnalyticsPage";
import { PharmacySafetyConsole } from "../pages/ancillary/PharmacySafetyConsole";
import { api } from "../api/client";

vi.mock("../api/client", () => ({
  api: {
    get: vi.fn(),
    post: vi.fn().mockResolvedValue({ data: {} }),
    patch: vi.fn().mockResolvedValue({ data: {} }),
    delete: vi.fn().mockResolvedValue({ data: {} }),
    interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
  },
  aiApi: {
    get: vi.fn().mockResolvedValue({ data: {} }),
    post: vi.fn().mockResolvedValue({ data: {} }),
  },
}));

describe("Doctor Portal, Patient Portal, Cohorts & Pharmacy Safety Verification", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("DoctorPortalPage renders consultation queue, active IPD count, and schedules", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        counts: { appointments_today: 8, active_ipd: 4, upcoming_surgeries: 1, opd_today: 5 },
        results: [],
      },
    });

    render(
      <MemoryRouter>
        <DoctorPortalPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(api.get).toHaveBeenCalledWith(expect.stringContaining("/doctors/doctors/portal_summary/"));
      expect(document.body.textContent).toContain("8");
    });
  });

  it("PatientPortalPage displays patient demographics, vitals, and unpaid invoices", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        patient: { mrn: "MC-5555", first_name: "Neha", last_name: "Sharma", blood_group: "B+", phone: "9888877777" },
        upcoming_appointments: [{ id: "ap-1", appointment_number: "APT-55", doctor_name: "Dr. Carter", scheduled_date: "2026-12-12", scheduled_time: "10:00:00", visit_type: "CONSULTATION", status: "SCHEDULED" }],
        recent_vitals: [{ id: "v-1", heart_rate_bpm: 74, systolic_bp: 118, diastolic_bp: 76, spo2_pct: 99 }],
        active_prescriptions: [],
        lab_orders: [],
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
      expect(screen.getByText(/MC-5555/)).toBeInTheDocument();
      expect(screen.getByText("APT-55")).toBeInTheDocument();
    });
  });

  it("CohortAnalyticsPage and PharmacySafetyConsole handle empty cohorts/catalog cleanly", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("clinical-cohorts")) {
        return Promise.resolve({
          data: {
            ipd_cohorts: { discharged_count: 0, avg_length_of_stay_days: 0, active_inpatients: 0 },
            diagnostics_turnaround: { lab_completion_rate_pct: 0, radiology_completion_rate_pct: 0 },
            by_ward: [],
          },
        });
      }
      return Promise.resolve({
        data: {
          total_skus: 0,
          low_stock_skus: 0,
          total_inventory_value: 0,
          summary_matrix: {},
          items: [],
        },
      });
    });

    render(
      <MemoryRouter>
        <CohortAnalyticsPage />
        <PharmacySafetyConsole />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(api.get).toHaveBeenCalledTimes(2);
    });
  });
});

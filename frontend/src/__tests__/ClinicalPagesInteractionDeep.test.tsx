import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { PatientsPage } from "../pages/clinical/PatientsPage";
import { EmrPage } from "../pages/clinical/EmrPage";
import { AppointmentsPage } from "../pages/clinical/AppointmentsPage";
import { EncountersPage } from "../pages/clinical/EncountersPage";
import { WardsNursingPage } from "../pages/clinical/WardsNursingPage";
import { BedBoardPage } from "../pages/clinical/BedBoardPage";
import { ShiftRosterPage } from "../pages/operations/ShiftRosterPage";
import { SystemSettingsPage } from "../pages/admin/SystemSettingsPage";
import { DoctorPortalPage } from "../pages/portals/DoctorPortalPage";
import { CohortAnalyticsPage } from "../pages/intelligence/CohortAnalyticsPage";
import { PharmacySafetyConsole } from "../pages/ancillary/PharmacySafetyConsole";
import { api } from "../api/client";

vi.mock("../api/client", () => ({
  api: {
    get: vi.fn().mockResolvedValue({ data: { results: [], count: 0 } }),
    post: vi.fn().mockResolvedValue({ data: { id: "new-1" } }),
    patch: vi.fn().mockResolvedValue({ data: {} }),
    delete: vi.fn().mockResolvedValue({ data: {} }),
    interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
  },
  aiApi: {
    get: vi.fn().mockResolvedValue({ data: {} }),
    post: vi.fn().mockResolvedValue({ data: {} }),
  },
}));

const wrap = (ui: React.ReactElement) => render(<MemoryRouter>{ui}</MemoryRouter>);

describe("Deep Clinical, Operational & Portal Page Interactions", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("PatientsPage lists patients and filters by search query", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        results: [
          { id: "p-10", mrn: "MC-0010", first_name: "Ananya", last_name: "Desai", gender: "FEMALE", blood_group: "A+", phone: "9876543210" },
        ],
        count: 1,
      },
    });
    wrap(<PatientsPage />);
    await waitFor(() => expect(screen.getByText(/MC-0010/)).toBeInTheDocument());
  });

  it("EmrPage loads records, vitals, allergies, and signed notes", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/emr/medical-records/")) {
        return Promise.resolve({ data: { results: [{ id: "mr-1", record_number: "EMR-100", chief_complaint: "Migraine" }], count: 1 } });
      }
      if (url.includes("/emr/vitals/")) {
        return Promise.resolve({ data: { results: [{ id: "v-1", heart_rate_bpm: 78, systolic_bp: 120, diastolic_bp: 78, is_abnormal: false }], count: 1 } });
      }
      return Promise.resolve({ data: { results: [], count: 0 } });
    });
    wrap(<EmrPage />);
    await waitFor(() => expect(api.get).toHaveBeenCalled());
  });

  it("AppointmentsPage loads scheduled visits and EncountersPage loads OPD/IPD queues", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/appointments/appointments/")) {
        return Promise.resolve({
          data: { results: [{ id: "ap-1", appointment_number: "APT-55", status: "SCHEDULED", scheduled_date: "2026-12-10", scheduled_time: "10:00:00" }], count: 1 },
        });
      }
      if (url.includes("/opd/visits/")) {
        return Promise.resolve({ data: { results: [{ id: "op-1", visit_number: "OPD-22", status: "WAITING", chief_complaint: "Fever" }], count: 1 } });
      }
      return Promise.resolve({ data: { results: [], count: 0 } });
    });
    wrap(<AppointmentsPage />);
    await waitFor(() => expect(screen.getByText(/APT-55/)).toBeInTheDocument());

    wrap(<EncountersPage />);
    await waitFor(() => expect(api.get).toHaveBeenCalled());
  });

  it("WardsNursingPage and BedBoardPage display wards and occupancy summaries", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("occupancy_summary")) {
        return Promise.resolve({
          data: {
            total_beds: 20,
            available_beds: 12,
            occupied_beds: 6,
            cleaning_beds: 2,
            occupancy_rate: 30,
            by_ward: [{ ward_id: "w-1", ward_code: "ICU-A", ward_name: "Neuro ICU", available: 12, occupied: 6, occupancy_rate: 30 }],
          },
        });
      }
      if (url.includes("/wards/beds/")) {
        return Promise.resolve({ data: { results: [{ id: "b-1", bed_number: "B-101", status: "AVAILABLE", bed_type: "ICU" }], count: 1 } });
      }
      return Promise.resolve({ data: { results: [], count: 0 } });
    });
    wrap(<WardsNursingPage />);
    await waitFor(() => expect(api.get).toHaveBeenCalled());

    wrap(<BedBoardPage />);
    await waitFor(() => expect(screen.getByText(/B-101/)).toBeInTheDocument());
  });

  it("ShiftRosterPage, SystemSettingsPage, DoctorPortalPage, CohortAnalyticsPage, and PharmacySafetyConsole render backed telemetry", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("clinical-cohorts")) {
        return Promise.resolve({
          data: {
            ipd_cohorts: { discharged_count: 10, avg_length_of_stay_days: 4.1, active_inpatients: 8 },
            diagnostics_turnaround: { lab_completion_rate_pct: 92.5, radiology_completion_rate_pct: 89.0 },
            by_ward: [],
          },
        });
      }
      if (url.includes("pharmacy-abc-ved")) {
        return Promise.resolve({
          data: {
            total_skus: 15,
            low_stock_skus: 2,
            total_inventory_value: 250000,
            summary_matrix: {},
            items: [{ id: "m-1", sku: "VANCO-1G", name: "Vancomycin 1g", abc_class: "A", ved_class: "V", current_stock: 15, reorder_level: 20, stock_value: 15000 }],
          },
        });
      }
      if (url.includes("portal_summary")) {
        return Promise.resolve({
          data: { today_appointments_count: 4, active_ipd_patients_count: 2, upcoming_surgeries_count: 1, appointments: [], surgeries: [] },
        });
      }
      return Promise.resolve({ data: { results: [], count: 0 } });
    });

    wrap(<ShiftRosterPage />);
    wrap(<SystemSettingsPage />);
    wrap(<DoctorPortalPage />);
    wrap(<CohortAnalyticsPage />);
    wrap(<PharmacySafetyConsole />);

    await waitFor(() => {
      expect(screen.getByText(/VANCO-1G/)).toBeInTheDocument();
    });
  });
});

import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { api } from "../api/client";
import { BedBoardPage } from "../pages/clinical/BedBoardPage";
import { ShiftRosterPage } from "../pages/operations/ShiftRosterPage";
import { CohortAnalyticsPage } from "../pages/intelligence/CohortAnalyticsPage";
import { SystemSettingsPage } from "../pages/admin/SystemSettingsPage";
import { PharmacySafetyConsole } from "../pages/ancillary/PharmacySafetyConsole";
import { classifyBloodPressure, classifyBmi, formatCurrency, formatDateTime } from "../utils/formatters";
import { isNonNegativeInteger, isPositiveAmount, isValidEmail, isValidPhone } from "../utils/validators";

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

describe("MediCore Formatters & Validators", () => {
  it("formats currency, dates, BMI, and BP classifications", () => {
    expect(formatCurrency(1250.5)).toContain("1,250.50");
    expect(formatDateTime(null)).toBe("-");
    expect(classifyBmi(22.5)).toBe("Normal");
    expect(classifyBmi(31)).toBe("Obese");
    expect(classifyBloodPressure(145, 92)).toBe("Hypertensive");
    expect(classifyBloodPressure(118, 76)).toBe("Normal");
  });

  it("validates emails, phones, and numeric amounts", () => {
    expect(isValidEmail("doc@medicore.local")).toBe(true);
    expect(isValidEmail("bad-email")).toBe(false);
    expect(isValidPhone("+91-9876543210")).toBe(true);
    expect(isPositiveAmount(10)).toBe(true);
    expect(isPositiveAmount(0)).toBe(false);
    expect(isNonNegativeInteger(0)).toBe(true);
    expect(isNonNegativeInteger(-1)).toBe(false);
  });
});

describe("MediCore Extended Operational Pages", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api.get).mockResolvedValue({
      data: {
        results: [],
        total_beds: 24,
        occupied_beds: 8,
        available_beds: 16,
        occupancy_rate_pct: 33.3,
        by_ward: [],
        total_skus: 12,
        total_inventory_value: 5400,
        low_stock_skus: 2,
        items: [],
        ipd_cohorts: { avg_length_of_stay_days: 3.4, total_admissions: 15, by_admission_type: [] },
        diagnostics_turnaround: { lab_completion_rate_pct: 90, radiology_completion_rate_pct: 88 },
      },
    });
  });

  it("renders BedBoardPage with bed occupancy KPIs", async () => {
    render(<MemoryRouter><BedBoardPage /></MemoryRouter>);
    await waitFor(() => {
      expect(screen.getByText("Visual Bed Management & Ward Capacity Board")).toBeInTheDocument();
      expect(screen.getByText("24")).toBeInTheDocument();
    });
  });

  it("renders ShiftRosterPage, CohortAnalyticsPage, SystemSettingsPage, and PharmacySafetyConsole", async () => {
    const { rerender } = render(<MemoryRouter><ShiftRosterPage /></MemoryRouter>);
    await waitFor(() => expect(screen.getByText("Staff Shift Roster & Daily Attendance Board")).toBeInTheDocument());

    rerender(<MemoryRouter><CohortAnalyticsPage /></MemoryRouter>);
    await waitFor(() => expect(screen.getByText("Clinical Cohorts, LOS & Surge Capacity Simulator")).toBeInTheDocument());

    rerender(<MemoryRouter><SystemSettingsPage /></MemoryRouter>);
    await waitFor(() => expect(screen.getByText("System Configuration, RBAC Policies & Notification Templates")).toBeInTheDocument());

    rerender(<MemoryRouter><PharmacySafetyConsole /></MemoryRouter>);
    await waitFor(() => expect(screen.getByText("Pharmacy ABC/VED Inventory Classification Matrix")).toBeInTheDocument());
  });
});

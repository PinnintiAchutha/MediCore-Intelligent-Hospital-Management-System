import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { ClinicalCalculatorsPage } from "../pages/clinical/ClinicalCalculatorsPage";
import { ExecutiveTelemetryPage } from "../pages/intelligence/ExecutiveTelemetryPage";
import { DataIntegrityPage } from "../pages/admin/DataIntegrityPage";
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

describe("Clinical Calculators, Executive Telemetry & Data Integrity Pages", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("ClinicalCalculatorsPage updates live NEWS2 and allergy warnings interactively", () => {
    render(
      <MemoryRouter>
        <ClinicalCalculatorsPage />
      </MemoryRouter>
    );

    expect(screen.getByText(/Bedside Clinical Decision Calculators/i)).toBeInTheDocument();
    expect(screen.getByText(/Cross-Reactivity Alert/i)).toBeInTheDocument();

    const medInput = screen.getByLabelText(/Proposed Medication Screener/i);
    fireEvent.change(medInput, { target: { value: "Paracetamol 500mg" } });
    expect(screen.getByText(/No direct or class cross-reactivity detected/i)).toBeInTheDocument();
  });

  it("ExecutiveTelemetryPage fetches /analytics/executive-summary/ and switches lookback window", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        lookback_days: 30,
        bed_metrics: { total_beds: 50, occupied_beds: 35, occupancy_pct: 70.0, discharged_count: 14, bed_turnover_ratio: 0.28, avg_length_of_stay_days: 3.4 },
        outpatient_metrics: { total_appointments: 120, completed_appointments: 98, noshow_count: 10, noshow_rate_pct: 8.3 },
        emergency_metrics: { total_er_visits: 18, esi_1_2_critical_cases: 5 },
        diagnostics_metrics: { total_lab_orders: 45, verified_lab_orders: 42, stat_lab_orders: 9, lab_completion_pct: 93.3 },
        revenue_cycle_metrics: { billed_amount: "95000.00", collected_amount: "81000.00", collection_efficiency_pct: 85.3 },
        department_utilization: [{ department_id: "d-1", department_code: "CARD", department_name: "Cardiology", appointments: 40, admissions: 12, total_encounters: 52 }],
      },
    });

    render(
      <MemoryRouter>
        <ExecutiveTelemetryPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Cardiology/)).toBeInTheDocument();
      expect(screen.getByText(/85.3%/)).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText(/Lookback Window/i), { target: { value: "90" } });
    await waitFor(() => {
      expect(api.get).toHaveBeenCalledWith("/analytics/executive-summary/?days=90");
    });
  });

  it("DataIntegrityPage displays cross-module checks and re-runs scan on demand", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        checked_at: "2026-12-09T10:00:00Z",
        status: "HEALTHY",
        total_critical_anomalies: 0,
        expired_stock_batches_warning: 1,
        checks: {
          orphan_occupied_beds: 0,
          duplicate_active_bed_allocations: 0,
          negative_medicine_batches: 0,
          paid_invoices_nonzero_balance: 0,
        },
      },
    });

    render(
      <MemoryRouter>
        <DataIntegrityPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/orphan_occupied_beds/)).toBeInTheDocument();
      expect(screen.getAllByText(/HEALTHY/).length).toBeGreaterThan(0);
    });

    fireEvent.click(screen.getByRole("button", { name: /Re-Run Audit/i }));
    await waitFor(() => {
      expect(api.get).toHaveBeenCalledTimes(2);
    });
  });
});

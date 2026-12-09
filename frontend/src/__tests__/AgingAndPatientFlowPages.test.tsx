import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { ReceivablesAgingPage } from "../pages/operations/ReceivablesAgingPage";
import { PatientFlowFunnelPage } from "../pages/intelligence/PatientFlowFunnelPage";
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

describe("Receivables Aging & Patient Flow Funnel Pages", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("ReceivablesAgingPage displays AR exposure buckets and overdue dunning queue", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        as_of_date: "2026-12-09",
        total_outstanding: "14500.00",
        overdue_invoices_count: 2,
        buckets: {
          current: { count: 1, amount: "2000.00" },
          days_1_30: { count: 1, amount: "4500.00" },
          days_31_60: { count: 0, amount: "0.00" },
          days_61_90: { count: 0, amount: "0.00" },
          days_90_plus: { count: 1, amount: "8000.00" },
        },
        action_queue: [
          {
            invoice_id: "inv-99",
            invoice_number: "INV-OLD-99",
            patient_name: "Suresh Kumar",
            due_date: "2026-08-01",
            days_past_due: 130,
            balance_due: "8000.00",
            dunning_stage: "COLLECTION_REVIEW",
          },
        ],
      },
    });

    render(
      <MemoryRouter>
        <ReceivablesAgingPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/INV-OLD-99/)).toBeInTheDocument();
      expect(screen.getByText(/COLLECTION REVIEW/i)).toBeInTheDocument();
      expect(screen.getByText(/\$14500\.00/)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Refresh Aging/i }));
    await waitFor(() => expect(api.get).toHaveBeenCalledTimes(2));
  });

  it("PatientFlowFunnelPage renders conversion KPIs and updates lookback window", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        lookback_days: 30,
        stages: [
          { stage: "Appointments Scheduled", count: 95 },
          { stage: "Emergency Intakes", count: 24 },
          { stage: "IPD Admissions", count: 18 },
        ],
        conversion_rates: {
          appointment_completion_pct: 84.2,
          er_to_ipd_conversion_pct: 37.5,
          ipd_discharge_finalization_pct: 88.9,
          surgery_completion_pct: 91.0,
        },
        er_intake_by_time_block: [{ window: "08:00-11:59", visits: 10 }],
      },
    });

    render(
      <MemoryRouter>
        <PatientFlowFunnelPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/84\.2%/)).toBeInTheDocument();
      expect(screen.getByText(/37\.5%/)).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText(/Window days/i), { target: { value: "90" } });
    await waitFor(() => {
      expect(api.get).toHaveBeenCalledWith("/analytics/patient-flow/?days=90");
    });
  });
});

import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { PayrollConsole } from "../pages/operations/PayrollConsole";
import { ClinicalCalculatorsPage } from "../pages/clinical/ClinicalCalculatorsPage";
import { api } from "../api/client";

vi.mock("../api/client", () => ({
  api: {
    get: vi.fn().mockResolvedValue({ data: { results: [] } }),
    post: vi.fn().mockResolvedValue({ data: { id: "ok" } }),
    patch: vi.fn().mockResolvedValue({ data: {} }),
    delete: vi.fn().mockResolvedValue({ data: {} }),
    interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
  },
  aiApi: {
    get: vi.fn().mockResolvedValue({ data: {} }),
    post: vi.fn().mockResolvedValue({ data: {} }),
  },
}));

describe("Payroll Run Creation & Calculator Interactions", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("PayrollConsole opens New Payroll Run modal and submits payroll_month & payroll_year", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: { results: [] } });

    render(
      <MemoryRouter>
        <PayrollConsole />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole("button", { name: /New Payroll Run/i }));
    expect(screen.getByText(/Initialize Payroll Period/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Create Batch/i }));

    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith(
        "/hr/payroll-runs/",
        expect.objectContaining({ payroll_month: 12, payroll_year: 2026 })
      );
    });
  });

  it("ClinicalCalculatorsPage updates BMI and NEWS2 dynamically when physiology changes", () => {
    render(
      <MemoryRouter>
        <ClinicalCalculatorsPage />
      </MemoryRouter>
    );

    const rrInput = screen.getByLabelText(/Resp Rate/i);
    const spo2Input = screen.getByLabelText(/SpO2/i);
    const sbpInput = screen.getByLabelText(/Systolic BP/i);
    const hrInput = screen.getByLabelText(/Heart Rate/i);

    fireEvent.change(rrInput, { target: { value: "27" } });
    fireEvent.change(spo2Input, { target: { value: "88" } });
    fireEvent.change(sbpInput, { target: { value: "85" } });
    fireEvent.change(hrInput, { target: { value: "136" } });

    expect(screen.getByText(/HIGH/)).toBeInTheDocument();
  });
});

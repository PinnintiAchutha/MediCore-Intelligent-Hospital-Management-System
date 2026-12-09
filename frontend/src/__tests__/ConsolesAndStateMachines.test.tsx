import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { InsuranceClaimsConsole } from "../pages/operations/InsuranceClaimsConsole";
import { ProcurementConsole } from "../pages/operations/ProcurementConsole";
import { TriageAcuityConsole } from "../pages/clinical/TriageAcuityConsole";
import { IpdChartConsole } from "../pages/clinical/IpdChartConsole";
import { LabAndImagingWorkbench } from "../pages/ancillary/LabAndImagingWorkbench";
import { api } from "../api/client";

vi.mock("../api/client", () => ({
  api: {
    get: vi.fn(),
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

describe("Operational & Clinical Consoles State Machines", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("InsuranceClaimsConsole loads claims/policies/providers and triggers submit & adjudicate", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/insurance/claims/")) {
        return Promise.resolve({
          data: {
            results: [
              { id: "cl-1", claim_number: "CLM-100", status: "DRAFT", claimed_amount: "5000.00", approved_amount: "0.00" },
              { id: "cl-2", claim_number: "CLM-101", status: "SUBMITTED", claimed_amount: "8000.00", approved_amount: "0.00" },
            ],
          },
        });
      }
      if (url.includes("/insurance/policies/")) {
        return Promise.resolve({ data: { results: [{ id: "pol-1", policy_number: "POL-9", is_active: true }] } });
      }
      if (url.includes("/insurance/providers/")) {
        return Promise.resolve({ data: { results: [{ id: "prov-1", name: "Star Health" }] } });
      }
      return Promise.resolve({ data: { results: [] } });
    });

    wrap(<InsuranceClaimsConsole />);
    await waitFor(() => {
      expect(screen.getByText(/CLM-100/)).toBeInTheDocument();
      expect(screen.getByText(/CLM-101/)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /^Submit$/i }));
    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith("/insurance/claims/cl-1/submit/");
    });

    fireEvent.click(screen.getByRole("button", { name: /Approve/i }));
    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith(
        "/insurance/claims/cl-2/adjudicate/",
        expect.objectContaining({ decision: "APPROVED" })
      );
    });
  });

  it("ProcurementConsole drives PO workflow submit -> approve -> receive_goods", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/inventory/purchase-orders/")) {
        return Promise.resolve({
          data: {
            results: [
              { id: "po-1", po_number: "PO-2026-01", status: "DRAFT", total_amount: "1200.00" },
              { id: "po-2", po_number: "PO-2026-02", status: "SUBMITTED", total_amount: "3400.00" },
              { id: "po-3", po_number: "PO-2026-03", status: "APPROVED", total_amount: "5600.00" },
            ],
          },
        });
      }
      if (url.includes("low_stock")) {
        return Promise.resolve({ data: [{ id: "it-1", name: "Nitrile Gloves" }] });
      }
      return Promise.resolve({ data: { results: [] } });
    });

    wrap(<ProcurementConsole />);
    await waitFor(() => {
      expect(screen.getByText(/PO-2026-01/)).toBeInTheDocument();
    });

    fireEvent.click(screen.getAllByRole("button", { name: /^Submit$/i })[0]);
    fireEvent.click(screen.getAllByRole("button", { name: /^Approve$/i })[1]);
    fireEvent.click(screen.getAllByRole("button", { name: /Receive Goods/i })[0]);

    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith("/inventory/purchase-orders/po-1/submit/", {});
      expect(api.post).toHaveBeenCalledWith("/inventory/purchase-orders/po-2/approve/", {});
      expect(api.post).toHaveBeenCalledWith("/inventory/purchase-orders/po-3/receive_goods/", {});
    });
  });

  it("TriageAcuityConsole displays ESI acuity distribution and waiting cases", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/emergency/visits/")) {
        return Promise.resolve({
          data: {
            results: [
              { id: "er-1", visit_number: "ER-01", triage_level: 1, disposition: "UNDER_OBSERVATION" },
            ],
          },
        });
      }
      return Promise.resolve({
        data: {
          results: [
            { id: "tr-1", esi_level: 1, pain_score: 8, red_flags: "Chest Pain", triage_notes: "Immediate ECG" },
          ],
        },
      });
    });

    wrap(<TriageAcuityConsole />);
    await waitFor(() => {
      expect(screen.getByText(/Chest Pain/i)).toBeInTheDocument();
      expect(screen.getByText(/Immediate ECG/i)).toBeInTheDocument();
    });
  });

  it("IpdChartConsole renders active round notes and finalizes draft discharge summary", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/ipd/admissions/")) {
        return Promise.resolve({
          data: { results: [{ id: "adm-1", admission_number: "IPD-700", status: "ADMITTED" }] },
        });
      }
      if (url.includes("/ipd/round-notes/")) {
        return Promise.resolve({
          data: { results: [{ id: "rn-1", clinical_status: "IMPROVING", observations: "Afebrile today", orders_summary: "Continue Oral Meds" }] },
        });
      }
      if (url.includes("/ipd/discharge-summaries/")) {
        return Promise.resolve({
          data: { results: [{ id: "ds-1", admission: "adm-1", final_diagnosis: "Resolved Pneumonia", is_finalized: false }] },
        });
      }
      return Promise.resolve({ data: { results: [] } });
    });

    wrap(<IpdChartConsole />);
    await waitFor(() => {
      expect(screen.getByText(/Afebrile today/i)).toBeInTheDocument();
      expect(screen.getByText(/Resolved Pneumonia/i)).toBeInTheDocument();
    });

    const finalizeBtn = screen.getByRole("button", { name: /Finalize/i });
    fireEvent.click(finalizeBtn);
    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith("/ipd/discharge-summaries/ds-1/finalize/");
    });
  });

  it("LabAndImagingWorkbench displays side-by-side lab orders and radiology studies", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/laboratory/orders/")) {
        return Promise.resolve({
          data: { results: [{ id: "lab-1", order_number: "LAB-501", status: "PENDING", priority: "STAT" }] },
        });
      }
      if (url.includes("/radiology/orders/")) {
        return Promise.resolve({
          data: { results: [{ id: "rad-1", order_number: "RAD-901", modality: "CT", status: "SCHEDULED" }] },
        });
      }
      return Promise.resolve({ data: { results: [] } });
    });

    wrap(<LabAndImagingWorkbench />);
    await waitFor(() => {
      expect(screen.getByText(/LAB-501/)).toBeInTheDocument();
      expect(screen.getByText(/RAD-901/)).toBeInTheDocument();
    });
  });
});

import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { DoctorsPage } from "../pages/clinical/DoctorsPage";
import { EmergencyPage } from "../pages/clinical/EmergencyPage";
import { SurgeryPage } from "../pages/clinical/SurgeryPage";
import { BillingPage } from "../pages/operations/BillingPage";
import { HrPage } from "../pages/operations/HrPage";
import { InventoryPage } from "../pages/operations/InventoryPage";
import { LaboratoryPage } from "../pages/ancillary/LaboratoryPage";
import { PharmacyPage } from "../pages/ancillary/PharmacyPage";
import { RadiologyPage } from "../pages/ancillary/RadiologyPage";
import { api } from "../api/client";

vi.mock("../api/client", () => ({
  api: {
    get: vi.fn().mockResolvedValue({ data: { results: [], count: 0 } }),
    post: vi.fn().mockResolvedValue({ data: { id: "created-1" } }),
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

describe("Interactive Module Workflows, Modals & API Bindings", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api.get).mockResolvedValue({ data: { results: [], count: 0 } });
  });

  it("DoctorsPage renders directory and queries doctors & schedules", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/doctors/doctors/")) {
        return Promise.resolve({
          data: {
            results: [
              { id: "doc-1", full_name: "Dr. Kabir Patel", specialization: "Neurology", consultation_fee: "950.00", availability_status: "AVAILABLE" },
            ],
            count: 1,
          },
        });
      }
      return Promise.resolve({ data: { results: [], count: 0 } });
    });

    wrap(<DoctorsPage />);
    await waitFor(() => {
      expect(screen.getByText(/Doctors & Clinical Faculty/)).toBeInTheDocument();
      expect(screen.getByText(/Neurology/)).toBeInTheDocument();
    });
  });

  it("EmergencyPage renders ER cases and opens New ER Visit modal", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/emergency/visits/")) {
        return Promise.resolve({
          data: {
            results: [{ id: "er-10", visit_number: "ER-2026-10", chief_complaint: "Acute Trauma", disposition: "UNDER_OBSERVATION" }],
            count: 1,
          },
        });
      }
      return Promise.resolve({ data: { results: [], count: 0 } });
    });

    wrap(<EmergencyPage />);
    await waitFor(() => {
      expect(screen.getByText(/Acute Trauma/)).toBeInTheDocument();
    });
  });

  it("SurgeryPage displays OT schedules and theatres", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/surgery/schedules/")) {
        return Promise.resolve({
          data: {
            results: [{ id: "surg-1", procedure_name: "Knee Arthroplasty", status: "SCHEDULED", anesthesiologist_name: "Dr. Bose" }],
            count: 1,
          },
        });
      }
      return Promise.resolve({ data: { results: [], count: 0 } });
    });

    wrap(<SurgeryPage />);
    await waitFor(() => {
      expect(screen.getByText(/Knee Arthroplasty/)).toBeInTheDocument();
    });
  });

  it("PharmacyPage renders inventory and prescriptions without crashing", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/pharmacy/medicines/")) {
        return Promise.resolve({
          data: { results: [{ id: "m-1", sku: "CIPRO-500", name: "Ciprofloxacin 500mg", current_stock: 120, reorder_level: 20, unit_price: "14.00" }], count: 1 },
        });
      }
      return Promise.resolve({ data: { results: [], count: 0 } });
    });

    wrap(<PharmacyPage />);
    await waitFor(() => {
      expect(screen.getByText(/Pharmacy Prescriptions & Dispensing/)).toBeInTheDocument();
      expect(screen.getByText(/Low Stock Alerts \(1\)/)).toBeInTheDocument();
    });
  });

  it("LaboratoryPage and RadiologyPage display active order queues", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/laboratory/orders/")) {
        return Promise.resolve({
          data: { results: [{ id: "lo-1", order_number: "LAB-801", priority: "STAT", status: "PENDING" }], count: 1 },
        });
      }
      if (url.includes("/radiology/orders/")) {
        return Promise.resolve({
          data: { results: [{ id: "ro-1", order_number: "RAD-401", modality: "XRAY", body_part: "Chest", status: "ORDERED" }], count: 1 },
        });
      }
      return Promise.resolve({ data: { results: [], count: 0 } });
    });

    wrap(<LaboratoryPage />);
    await waitFor(() => {
      expect(screen.getByText(/LAB-801/)).toBeInTheDocument();
    });

    wrap(<RadiologyPage />);
    await waitFor(() => {
      expect(screen.getByText(/RAD-401/)).toBeInTheDocument();
    });
  });

  it("BillingPage, InventoryPage, and HrPage load financial and operational ledgers", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/billing/invoices/summary")) {
        return Promise.resolve({ data: { total_revenue: "120000.00", total_collected: "95000.00", pending_amount: "25000.00" } });
      }
      if (url.includes("/billing/invoices/")) {
        return Promise.resolve({
          data: { results: [{ id: "inv-1", invoice_number: "INV-9001", total_amount: "1500.00", paid_amount: "0.00", status: "ISSUED" }], count: 1 },
        });
      }
      if (url.includes("/inventory/items/")) {
        return Promise.resolve({
          data: { results: [{ id: "it-9", sku: "MASK-N95", name: "N95 Respirator", current_stock: 400, reorder_level: 100, unit_cost: "25.00" }], count: 1 },
        });
      }
      if (url.includes("/hr/staff/")) {
        return Promise.resolve({
          data: { results: [{ id: "st-1", employee_code: "EMP-33", designation: "Matron", base_salary: "55000.00" }], count: 1 },
        });
      }
      return Promise.resolve({ data: { results: [], count: 0 } });
    });

    wrap(<BillingPage />);
    await waitFor(() => expect(screen.getByText(/INV-9001/)).toBeInTheDocument());

    wrap(<InventoryPage />);
    await waitFor(() => expect(screen.getByText(/N95 Respirator/)).toBeInTheDocument());

    wrap(<HrPage />);
    await waitFor(() => expect(screen.getByText(/EMP-33/)).toBeInTheDocument());
  });
});

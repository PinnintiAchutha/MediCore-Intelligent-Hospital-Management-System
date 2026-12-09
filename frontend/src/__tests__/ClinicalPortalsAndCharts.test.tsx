import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { NotificationsCenterPage } from "../pages/admin/NotificationsCenterPage";
import { PatientChart360Page } from "../pages/clinical/PatientChart360Page";
import { PayrollConsole } from "../pages/operations/PayrollConsole";
import { SecurityAuditPage } from "../pages/admin/SecurityAuditPage";
import { api } from "../api/client";

vi.mock("../api/client", () => ({
  api: {
    get: vi.fn(),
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

describe("Extended Admin, Clinical 360 & Payroll Consoles", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("NotificationsCenterPage loads messages/templates and triggers mark-all-read", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/notifications/unread_count")) {
        return Promise.resolve({ data: { unread_count: 2 } });
      }
      if (url.includes("/notifications/templates")) {
        return Promise.resolve({
          data: { results: [{ id: "tpl-1", code: "LAB_STAT", name: "STAT Alert", channel: "IN_APP", subject_template: "STAT Lab", body_template: "Ready", is_active: true }] },
        });
      }
      return Promise.resolve({
        data: {
          results: [
            { id: "n-1", title: "Critical Lab Result", message: "Potassium 6.4", channel: "IN_APP", priority: "HIGH", is_read: false },
          ],
        },
      });
    });

    render(
      <MemoryRouter>
        <NotificationsCenterPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Critical Lab Result/)).toBeInTheDocument();
      expect(screen.getByText(/LAB_STAT/)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Mark All Read/i }));
    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith("/notifications/mark_all_read/", {});
    });
  });

  it("PatientChart360Page loads vitals, allergies, diagnoses and computes NEWS2 banner", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/patients/patients/")) {
        return Promise.resolve({
          data: { id: "pat-9", mrn: "MC-0009", first_name: "Meera", last_name: "Nair", gender: "F", date_of_birth: "1988-02-14", blood_group: "O+", phone: "9999999999" },
        });
      }
      if (url.includes("/emr/vitals/")) {
        return Promise.resolve({
          data: {
            results: [
              { id: "v-1", heart_rate: 118, systolic_bp: 92, spo2_percent: 93, respiratory_rate: 22, temperature_c: 38.6, weight_kg: 62, height_cm: 164 },
            ],
          },
        });
      }
      if (url.includes("/emr/allergies/")) {
        return Promise.resolve({ data: { results: [{ id: "alg-1", allergen: "Sulfa", severity: "MODERATE", reaction: "Rash" }] } });
      }
      if (url.includes("/emr/diagnoses/")) {
        return Promise.resolve({ data: { results: [{ id: "dx-1", icd10_code: "J18.9", description: "Community Pneumonia", status: "ACTIVE" }] } });
      }
      return Promise.resolve({ data: { timeline: [{ id: "ev-1", event_type: "OPD", summary: "Initial consult", timestamp: "2026-12-01" }] } });
    });

    render(
      <MemoryRouter initialEntries={["/patients/pat-9"]}>
        <Routes>
          <Route path="/patients/:id" element={<PatientChart360Page />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Meera Nair/)).toBeInTheDocument();
      expect(screen.getByText(/NEWS2 Advisory Score/i)).toBeInTheDocument();
      expect(screen.getByText(/J18.9/)).toBeInTheDocument();
      expect(screen.getByText(/Sulfa/)).toBeInTheDocument();
    });
  });

  it("PayrollConsole drives generate_payslips and approve_and_pay actions", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/hr/payroll-runs/")) {
        return Promise.resolve({
          data: {
            results: [
              { id: "run-1", payroll_month: 11, payroll_year: 2026, status: "DRAFT", total_gross: "0.00", total_net: "0.00" },
              { id: "run-2", payroll_month: 12, payroll_year: 2026, status: "PROCESSED", total_gross: "45000.00", total_net: "39000.00" },
            ],
          },
        });
      }
      return Promise.resolve({
        data: {
          results: [{ id: "slip-1", payroll_run: "run-2", staff_code: "EMP-100", basic_salary: "4000.00", allowances: "500.00", deductions: "300.00", net_salary: "4200.00" }],
        },
      });
    });

    render(
      <MemoryRouter>
        <PayrollConsole />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/2026-11/)).toBeInTheDocument();
      expect(screen.getByText(/EMP-100/)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Generate Slips/i }));
    fireEvent.click(screen.getByRole("button", { name: /Approve & Pay/i }));

    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith("/hr/payroll-runs/run-1/generate_payslips/", {});
      expect(api.post).toHaveBeenCalledWith("/hr/payroll-runs/run-2/approve_and_pay/", {});
    });
  });

  it("SecurityAuditPage renders audit logs and security alert posture", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/audit/security-alerts/summary")) {
        return Promise.resolve({ data: { total_alerts: 3, unresolved_alerts: 1 } });
      }
      if (url.includes("/audit/security-alerts")) {
        return Promise.resolve({
          data: {
            results: [
              { id: "al-1", alert_type: "BRUTE_FORCE_LOCKOUT", severity: "HIGH", is_resolved: false, message: "5 failed attempts", source_ip: "127.0.0.1" },
            ],
          },
        });
      }
      return Promise.resolve({
        data: { results: [{ id: "lg-1", action: "LOGIN", resource_type: "User", actor_email: "admin@medicore.local", created_at: "2026-12-09T10:00:00Z" }] },
      });
    });

    render(
      <MemoryRouter>
        <SecurityAuditPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Security Monitoring & Immutable Audit Trail/i)).toBeInTheDocument();
      expect(screen.getByText(/BRUTE_FORCE_LOCKOUT/i)).toBeInTheDocument();
    });
  });
});

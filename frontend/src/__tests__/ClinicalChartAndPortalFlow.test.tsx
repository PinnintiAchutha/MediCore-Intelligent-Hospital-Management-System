import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { PayrollConsole } from "../pages/operations/PayrollConsole";
import { PatientChart360Page } from "../pages/clinical/PatientChart360Page";
import { ProfileSecurityPage } from "../pages/auth/ProfileSecurityPage";
import { AuthProvider } from "../auth/AuthContext";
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

describe("Payroll PDF, Patient 360 Edge States & Profile Security Flows", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
    if (!URL.createObjectURL) {
      URL.createObjectURL = vi.fn(() => "blob:mock-url");
    }
    if (!URL.revokeObjectURL) {
      URL.revokeObjectURL = vi.fn();
    }
  });

  it("PayrollConsole downloads payslip PDF using /hr/payslips/:id/download_payslip/", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/hr/payroll-runs/")) {
        return Promise.resolve({ data: { results: [] } });
      }
      if (url.includes("download_payslip")) {
        return Promise.resolve({ data: new Blob(["%PDF-1.4 mock"], { type: "application/pdf" }) });
      }
      return Promise.resolve({
        data: {
          results: [
            { id: "slip-99", payroll_run: "r1", staff_code: "EMP-99", basic_salary: "5000", allowances: "500", deductions: "200", net_salary: "5300" },
          ],
        },
      });
    });

    render(
      <MemoryRouter>
        <PayrollConsole />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText(/EMP-99/)).toBeInTheDocument());
    fireEvent.click(screen.getByRole("button", { name: /Payslip PDF/i }));
    await waitFor(() => {
      expect(api.get).toHaveBeenCalledWith("/hr/payslips/slip-99/download_payslip/", { responseType: "blob" });
    });
  });

  it("PatientChart360Page renders clean error state when patient API rejects", async () => {
    vi.mocked(api.get).mockRejectedValue(new Error("404 Patient Not Found"));
    render(
      <MemoryRouter initialEntries={["/patients/missing-id"]}>
        <Routes>
          <Route path="/patients/:id" element={<PatientChart360Page />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Unable to load 360-degree clinical chart/i)).toBeInTheDocument();
    });
  });

  it("ProfileSecurityPage loads user sessions and triggers MFA secret generation", async () => {
    const userObj = {
      id: "u1",
      email: "doc@medicore.local",
      username: "doc",
      first_name: "Arjun",
      last_name: "Mehta",
      full_name: "Arjun Mehta",
      role: "doctor",
      hospital: "h1",
      hospital_name: "MediCore General",
      mfa_enabled: false,
      is_active: true,
    };
    localStorage.setItem("medicore_access", "jwt-abc");
    localStorage.setItem("medicore_user", JSON.stringify(userObj));

    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url === "/auth/me/") return Promise.resolve({ data: userObj });
      return Promise.resolve({ data: { results: [] } });
    });
    vi.mocked(api.post).mockResolvedValue({ data: { secret_hex: "deadbeef1234", current_sample_code: "654321" } });

    render(
      <AuthProvider>
        <MemoryRouter>
          <ProfileSecurityPage />
        </MemoryRouter>
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Account Profile, MFA & Session Security")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Generate MFA Secret/i })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Generate MFA Secret/i }));
    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith("/auth/mfa/", { action: "generate" });
    });
  });
});

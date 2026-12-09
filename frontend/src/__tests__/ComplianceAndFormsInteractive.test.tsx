import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { ComplianceReadinessPage } from "../pages/admin/ComplianceReadinessPage";
import { NotificationsCenterPage } from "../pages/admin/NotificationsCenterPage";
import { DoctorScheduleBuilderPage } from "../pages/operations/DoctorScheduleBuilderPage";
import { AuthProvider } from "../auth/AuthContext";
import { api } from "../api/client";

vi.mock("../api/client", () => ({
  api: {
    get: vi.fn().mockResolvedValue({ data: { results: [], count: 0 } }),
    post: vi.fn().mockResolvedValue({ data: { id: "new-id" } }),
    patch: vi.fn().mockResolvedValue({ data: {} }),
    delete: vi.fn().mockResolvedValue({ data: {} }),
    interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
  },
  aiApi: {
    get: vi.fn().mockResolvedValue({ data: {} }),
    post: vi.fn().mockResolvedValue({ data: {} }),
  },
}));

describe("Compliance Safeguards & Interactive Modal Flows", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("ComplianceReadinessPage renders all technical safeguard controls and refreshes on click", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        generated_at: "2026-12-09T11:00:00Z",
        readiness_score_pct: 83.3,
        controls_passed: 5,
        controls_total: 6,
        disclaimer: "Internal engineering safeguards checklist only.",
        controls: [
          { control_id: "CTRL-ENC-01", name: "Patient National ID Fernet Encryption", status: "PASS", details: "All encrypted." },
          { control_id: "CTRL-SEC-01", name: "Open Security Alert Triage", status: "WARN", details: "1 open alert." },
        ],
      },
    });

    render(
      <MemoryRouter>
        <ComplianceReadinessPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/CTRL-ENC-01/)).toBeInTheDocument();
      expect(screen.getByText(/83.3%/)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Refresh Posture/i }));
    await waitFor(() => {
      expect(api.get).toHaveBeenCalledTimes(2);
    });
  });

  it("NotificationsCenterPage opens New Template modal and posts payload cleanly", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("unread_count")) return Promise.resolve({ data: { unread_count: 0 } });
      return Promise.resolve({ data: { results: [] } });
    });

    render(
      <MemoryRouter>
        <NotificationsCenterPage />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole("button", { name: /New Template/i }));
    expect(screen.getByText(/Create Notification Template/i)).toBeInTheDocument();

    const inputs = screen.getAllByRole("textbox");
    fireEvent.change(inputs[0], { target: { value: "APPT_REMINDER" } });
    fireEvent.change(inputs[1], { target: { value: "Appointment Reminder" } });
    fireEvent.change(inputs[2], { target: { value: "Upcoming Visit" } });
    fireEvent.change(inputs[3], { target: { value: "Reminder body text" } });

    fireEvent.click(screen.getByRole("button", { name: /Save Template/i }));
    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith(
        "/notifications/templates/",
        expect.objectContaining({ code: "APPT_REMINDER" })
      );
    });
  });

  it("DoctorScheduleBuilderPage opens Add Roster Block modal and saves weekly schedule", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/doctors/doctors/")) {
        return Promise.resolve({ data: { results: [{ id: "d-99", full_name: "Dr. Kapoor", specialization: "Orthopedics" }] } });
      }
      return Promise.resolve({ data: { results: [] } });
    });

    render(
      <MemoryRouter>
        <DoctorScheduleBuilderPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText(/Dr\. Kapoor/)).toBeInTheDocument());
    fireEvent.click(screen.getByRole("button", { name: /Add Roster Block/i }));
    expect(screen.getByText(/Add Weekly Doctor Schedule/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Save Schedule/i }));
    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith(
        "/doctors/schedules/",
        expect.objectContaining({ doctor: "d-99" })
      );
    });
  });
});

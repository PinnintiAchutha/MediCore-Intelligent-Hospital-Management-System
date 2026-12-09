import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { NotificationsCenterPage } from "../pages/admin/NotificationsCenterPage";
import { ReceivablesAgingPage } from "../pages/operations/ReceivablesAgingPage";
import { PatientFlowFunnelPage } from "../pages/intelligence/PatientFlowFunnelPage";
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

describe("Interactive Filters, API Error States & Critical Warnings", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("NotificationsCenterPage filters by Unread Only and channel selector", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("unread_count")) return Promise.resolve({ data: { unread_count: 1 } });
      if (url.includes("templates")) return Promise.resolve({ data: { results: [] } });
      return Promise.resolve({
        data: {
          results: [
            { id: "n-1", title: "Unread SMS Notice", message: "Appt tomorrow", channel: "SMS", priority: "NORMAL", is_read: false },
            { id: "n-2", title: "Read Email Notice", message: "Receipt sent", channel: "EMAIL", priority: "LOW", is_read: true },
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
      expect(screen.getByText("Unread SMS Notice")).toBeInTheDocument();
      expect(screen.getByText("Read Email Notice")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Unread Only/i }));
    expect(screen.queryByText("Read Email Notice")).not.toBeInTheDocument();
    expect(screen.getByText("Unread SMS Notice")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /All Messages/i }));
    fireEvent.change(screen.getByLabelText(/Filter channel/i), { target: { value: "EMAIL" } });
    expect(screen.queryByText("Unread SMS Notice")).not.toBeInTheDocument();
    expect(screen.getByText("Read Email Notice")).toBeInTheDocument();
  });

  it("DataIntegrityPage highlights critical anomalies when detected", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        checked_at: "2026-12-09T12:00:00Z",
        status: "ISSUES_DETECTED",
        total_critical_anomalies: 2,
        expired_stock_batches_warning: 0,
        checks: { orphan_occupied_beds: 2 },
      },
    });

    render(
      <MemoryRouter>
        <DataIntegrityPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("ISSUES_DETECTED")).toBeInTheDocument();
      expect(screen.getByText("CRITICAL")).toBeInTheDocument();
    });
  });

  it("ReceivablesAgingPage and PatientFlowFunnelPage display graceful error banners on API failure", async () => {
    vi.mocked(api.get).mockRejectedValue(new Error("500 Internal Server Error"));

    render(
      <MemoryRouter>
        <ReceivablesAgingPage />
        <PatientFlowFunnelPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Failed to load accounts receivable aging analytics/i)).toBeInTheDocument();
      expect(screen.getByText(/Unable to load hospital patient flow metrics/i)).toBeInTheDocument();
    });
  });
});

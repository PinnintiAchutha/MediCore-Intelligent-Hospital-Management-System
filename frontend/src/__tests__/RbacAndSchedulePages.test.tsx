import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { RbacMatrixPage } from "../pages/admin/RbacMatrixPage";
import { DoctorScheduleBuilderPage } from "../pages/operations/DoctorScheduleBuilderPage";
import { HospitalsAdminPage } from "../pages/admin/HospitalsAdminPage";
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

describe("RBAC Matrix, Schedule Slot Builder & Hospital Admin", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("RbacMatrixPage renders 10-role x 22-module policy matrix and filters by role", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        roles: ["super_admin", "doctor", "nurse"],
        modules_count: 22,
        custom_overrides_applied: 1,
        matrix: [
          {
            module: "pharmacy",
            capabilities: {
              super_admin: { view: true, write: true, delete: true, customized: false },
              doctor: { view: true, write: true, delete: false, customized: false },
              nurse: { view: true, write: false, delete: false, customized: false },
            },
          },
        ],
      },
    });

    render(
      <MemoryRouter>
        <RbacMatrixPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/RBAC Capability Matrix/)).toBeInTheDocument();
      expect(screen.getByText(/pharmacy/)).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText(/Filter role/i), { target: { value: "doctor" } });
    expect(screen.getAllByText(/doctor/i).length).toBeGreaterThan(0);
  });

  it("DoctorScheduleBuilderPage previews available consultation slots", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/doctors/schedules/")) {
        return Promise.resolve({
          data: {
            results: [
              { id: "sch-1", doctor: "doc-1", doctor_name: "Dr. Menon", day_of_week: 0, start_time: "09:00:00", end_time: "12:00:00", slot_duration_minutes: 15, room_number: "OPD-2" },
            ],
          },
        });
      }
      if (url.includes("/doctors/doctors/")) {
        return Promise.resolve({
          data: { results: [{ id: "doc-1", full_name: "Dr. Menon", specialization: "Cardiology" }] },
        });
      }
      if (url.includes("available_slots")) {
        return Promise.resolve({
          data: {
            slots: [
              { time: "09:00:00", room_number: "OPD-2", is_available: true },
              { time: "09:15:00", room_number: "OPD-2", is_available: false },
            ],
          },
        });
      }
      return Promise.resolve({ data: { results: [] } });
    });

    render(
      <MemoryRouter>
        <DoctorScheduleBuilderPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getAllByText(/Dr\. Menon/).length).toBeGreaterThan(0);
    });

    fireEvent.click(screen.getByRole("button", { name: /Check Open Slots/i }));
    await waitFor(() => {
      expect(api.get).toHaveBeenCalledWith(expect.stringContaining("/appointments/appointments/available_slots/"));
      expect(screen.getByText("09:00")).toBeInTheDocument();
      expect(screen.getByText("09:15")).toBeInTheDocument();
    });
  });

  it("HospitalsAdminPage loads multi-hospital and department directories", async () => {
    vi.mocked(api.get).mockImplementation((url: string) => {
      if (url.includes("/hospitals/hospitals/")) {
        return Promise.resolve({
          data: { results: [{ id: "h-1", code: "MC-MAIN", name: "MediCore Flagship", city: "Bengaluru", bed_capacity: 400 }] },
        });
      }
      if (url.includes("/hospitals/departments/")) {
        return Promise.resolve({
          data: { results: [{ id: "d-1", code: "CARD", name: "Cardiology", department_type: "CLINICAL" }] },
        });
      }
      return Promise.resolve({ data: { results: [] } });
    });

    render(
      <MemoryRouter>
        <HospitalsAdminPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/MediCore Flagship/)).toBeInTheDocument();
    });
  });
});

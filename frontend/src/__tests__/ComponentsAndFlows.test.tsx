import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { api, aiApi } from "../api/client";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { Drawer } from "../components/Drawer";
import { EmptyState } from "../components/EmptyState";
import { ErrorBoundary } from "../components/ErrorBoundary";
import { FormField } from "../components/FormField";
import { LoadingSkeleton } from "../components/LoadingSkeleton";
import { Modal } from "../components/Modal";
import { NotificationBell } from "../components/NotificationBell";
import { PageHeader } from "../components/PageHeader";
import { SearchFilterBar } from "../components/SearchFilterBar";
import { Tabs } from "../components/Tabs";
import { PatientsPage } from "../pages/clinical/PatientsPage";
import { EmrPage } from "../pages/clinical/EmrPage";
import { DoctorsPage } from "../pages/clinical/DoctorsPage";
import { AppointmentsPage } from "../pages/clinical/AppointmentsPage";
import { EncountersPage } from "../pages/clinical/EncountersPage";
import { EmergencyPage } from "../pages/clinical/EmergencyPage";
import { WardsNursingPage } from "../pages/clinical/WardsNursingPage";
import { SurgeryPage } from "../pages/clinical/SurgeryPage";
import { PharmacyPage } from "../pages/ancillary/PharmacyPage";
import { LaboratoryPage } from "../pages/ancillary/LaboratoryPage";
import { RadiologyPage } from "../pages/ancillary/RadiologyPage";
import { BillingPage } from "../pages/operations/BillingPage";
import { InventoryPage } from "../pages/operations/InventoryPage";
import { HrPage } from "../pages/operations/HrPage";
import { HospitalsAdminPage } from "../pages/admin/HospitalsAdminPage";
import { SecurityAuditPage } from "../pages/admin/SecurityAuditPage";
import { AiIntelligencePage } from "../pages/intelligence/AiIntelligencePage";

vi.mock("../api/client", () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
    interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
  },
  aiApi: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

describe("MediCore Reusable Components", () => {
  it("renders PageHeader, SearchFilterBar, Tabs, FormField, EmptyState, LoadingSkeleton", () => {
    const onSearch = vi.fn();
    const onTab = vi.fn();
    render(
      <div>
        <PageHeader title="Test Header" subtitle="Sub" />
        <SearchFilterBar search="" onSearchChange={onSearch} />
        <Tabs tabs={[{ key: "a", label: "Tab A", badge: 3 }]} activeKey="a" onChange={onTab} />
        <FormField label="Email" required error="Required">
          <input aria-label="email" />
        </FormField>
        <EmptyState title="Nothing here" />
        <LoadingSkeleton rows={2} />
      </div>
    );
    expect(screen.getByText("Test Header")).toBeInTheDocument();
    expect(screen.getByText("Tab A")).toBeInTheDocument();
    expect(screen.getByText("Required")).toBeInTheDocument();
    expect(screen.getByText("Nothing here")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Tab A"));
    expect(onTab).toHaveBeenCalledWith("a");
  });

  it("renders Modal, Drawer, ConfirmDialog, and NotificationBell", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: { unread_count: 2, results: [] } });
    const onConfirm = vi.fn();
    const onClose = vi.fn();
    render(
      <div>
        <Modal open={true} title="Sample Modal" onClose={onClose}>
          <span>Modal Body</span>
        </Modal>
        <Drawer open={true} title="Sample Drawer" onClose={onClose}>
          <span>Drawer Body</span>
        </Drawer>
        <ConfirmDialog
          open={true}
          title="Delete Item"
          message="Are you sure?"
          onConfirm={onConfirm}
          onCancel={onClose}
        />
        <NotificationBell />
      </div>
    );
    expect(screen.getByText("Sample Modal")).toBeInTheDocument();
    expect(screen.getByText("Sample Drawer")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Confirm"));
    expect(onConfirm).toHaveBeenCalled();
    await waitFor(() => expect(screen.getByText("2")).toBeInTheDocument());
  });

  it("ErrorBoundary catches child render error", () => {
    const Broken = () => {
      throw new Error("Boom");
    };
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    render(
      <ErrorBoundary>
        <Broken />
      </ErrorBoundary>
    );
    expect(screen.getByText(/Something went wrong/i)).toBeInTheDocument();
    spy.mockRestore();
  });
});

describe("MediCore Module Pages Integration Render", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api.get).mockResolvedValue({ data: { count: 0, results: [], total_alerts: 0 } });
    vi.mocked(aiApi.get).mockResolvedValue({ data: { models: {} } });
    vi.mocked(aiApi.post).mockResolvedValue({
      data: { forecasts: [], department_analyses: [], total_predicted_demand: 100 },
    });
  });

  const PAGES: Array<[string, React.ReactElement]> = [
    ["PatientsPage", <PatientsPage key="p" />],
    ["EmrPage", <EmrPage key="e" />],
    ["DoctorsPage", <DoctorsPage key="d" />],
    ["AppointmentsPage", <AppointmentsPage key="a" />],
    ["EncountersPage", <EncountersPage key="en" />],
    ["EmergencyPage", <EmergencyPage key="er" />],
    ["WardsNursingPage", <WardsNursingPage key="wn" />],
    ["SurgeryPage", <SurgeryPage key="s" />],
    ["PharmacyPage", <PharmacyPage key="ph" />],
    ["LaboratoryPage", <LaboratoryPage key="lab" />],
    ["RadiologyPage", <RadiologyPage key="rad" />],
    ["BillingPage", <BillingPage key="bil" />],
    ["InventoryPage", <InventoryPage key="inv" />],
    ["HrPage", <HrPage key="hr" />],
    ["HospitalsAdminPage", <HospitalsAdminPage key="ha" />],
    ["SecurityAuditPage", <SecurityAuditPage key="sa" />],
    ["AiIntelligencePage", <AiIntelligencePage key="ai" />],
  ];

  it.each(PAGES)("renders %s without crashing and queries backend", async (_name, element) => {
    render(<MemoryRouter>{element}</MemoryRouter>);
    await waitFor(() => {
      expect(vi.mocked(api.get).mock.calls.length + vi.mocked(aiApi.get).mock.calls.length).toBeGreaterThan(0);
    });
  });
});

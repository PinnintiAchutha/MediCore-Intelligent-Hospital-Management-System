import { beforeEach, describe, expect, it, vi } from "vitest";
import { api, aiApi } from "../api/client";
import { authApi } from "../api/authApi";
import { patientsApi } from "../api/patientsApi";
import { clinicalApi } from "../api/clinicalApi";
import { pharmacyApi } from "../api/pharmacyApi";
import { diagnosticsApi } from "../api/diagnosticsApi";
import { financeApi } from "../api/financeApi";
import { inventoryApi } from "../api/inventoryApi";
import { hrApi } from "../api/hrApi";
import { adminApi } from "../api/adminApi";
import { aiServiceApi } from "../api/aiApi";

vi.mock("../api/client", () => ({
  api: {
    get: vi.fn().mockResolvedValue({ data: { results: [], count: 0 } }),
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

describe("MediCore Typed API Clients", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("authApi exports and invokes auth endpoints", async () => {
    await authApi.getMe();
    expect(api.get).toHaveBeenCalledWith("/auth/me/");
    await authApi.listUsers({ page: 1 });
    expect(api.get).toHaveBeenCalled();
  });

  it("patientsApi exports and invokes patient endpoints", async () => {
    await patientsApi.listPatients({ search: "Asha" });
    expect(api.get).toHaveBeenCalled();
    await patientsApi.getPortalSummary("p1");
    expect(api.get).toHaveBeenCalled();
  });

  it("clinicalApi invokes EMR, doctor, appointment, OPD, IPD, ER endpoints", async () => {
    await clinicalApi.listAppointments();
    await clinicalApi.listDoctors();
    await clinicalApi.listOPDVisits();
    await clinicalApi.listIPDAdmissions();
    await clinicalApi.listEmergencyVisits();
    expect(api.get).toHaveBeenCalledTimes(5);
  });

  it("pharmacyApi and diagnosticsApi invoke pharmacy, lab, radiology endpoints", async () => {
    await pharmacyApi.listMedicines();
    await pharmacyApi.listPrescriptions();
    await diagnosticsApi.listLabOrders();
    await diagnosticsApi.listRadiologyOrders();
    expect(api.get).toHaveBeenCalledTimes(4);
  });

  it("financeApi, inventoryApi, hrApi, adminApi invoke operational endpoints", async () => {
    await financeApi.listInvoices();
    await financeApi.listClaims();
    await inventoryApi.listItems();
    await inventoryApi.listPurchaseOrders();
    await hrApi.listStaff();
    await hrApi.listPayrollRuns();
    await adminApi.listHospitals();
    await adminApi.listAuditLogs();
    expect(api.get).toHaveBeenCalledTimes(8);
  });

  it("aiServiceApi invokes local FastAPI intelligence endpoints", async () => {
    await aiServiceApi.getModels();
    await aiServiceApi.forecastAdmissions({ horizon_days: 7, total_beds: 100, current_occupied_beds: 80 });
    expect(aiApi.get).toHaveBeenCalled();
    expect(aiApi.post).toHaveBeenCalled();
  });
});

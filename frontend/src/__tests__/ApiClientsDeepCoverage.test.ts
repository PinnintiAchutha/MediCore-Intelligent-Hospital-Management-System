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
import { wardsNursingSurgeryApi } from "../api/wardsNursingSurgeryApi";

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

describe("Comprehensive Typed API Client Method Verification", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("authApi covers login, refresh, mfa, password change, sessions, and policies", async () => {
    await authApi.login({ email: "a@b.c", password: "pw" });
    await authApi.refreshToken("ref-tok");
    await authApi.logout("ref-tok");
    await authApi.mfaAction({ action: "generate" });
    await authApi.changePassword({ current_password: "old", new_password: "new" });
    await authApi.listSessions();
    await authApi.listPolicies();
    await authApi.unlockUser("u-1");
    expect(api.post).toHaveBeenCalledTimes(6);
    expect(api.get).toHaveBeenCalledTimes(2);
  });

  it("clinicalApi covers EMR, vitals, allergies, diagnoses, notes, OPD, IPD, and ER", async () => {
    await clinicalApi.listMedicalRecords();
    await clinicalApi.listVitals();
    await clinicalApi.listAllergies();
    await clinicalApi.listDiagnoses();
    await clinicalApi.listClinicalNotes();
    await clinicalApi.signClinicalNote("note-1");
    await clinicalApi.checkInAppointment("appt-1");
    await clinicalApi.startAppointment("appt-1");
    await clinicalApi.completeAppointment("appt-1");
    await clinicalApi.startOPDConsultation("opd-1");
    await clinicalApi.finalizeDischargeSummary("ds-1");
    await clinicalApi.listTriageAssessments();
    expect(api.get).toHaveBeenCalledTimes(6);
    expect(api.post).toHaveBeenCalledTimes(6);
  });

  it("wardsNursingSurgeryApi covers wards, beds, MAR, handovers, and OT actions", async () => {
    await wardsNursingSurgeryApi.listWards();
    await wardsNursingSurgeryApi.listBeds();
    await wardsNursingSurgeryApi.getBedOccupancySummary();
    await wardsNursingSurgeryApi.allocateBed("b-1", { patient: "p-1" });
    await wardsNursingSurgeryApi.releaseBed("b-1");
    await wardsNursingSurgeryApi.markBedClean("b-1");
    await wardsNursingSurgeryApi.listCarePlans();
    await wardsNursingSurgeryApi.administerMedication("mar-1");
    await wardsNursingSurgeryApi.acknowledgeHandover("ho-1");
    await wardsNursingSurgeryApi.listOperationTheatres();
    await wardsNursingSurgeryApi.startSurgery("s-1");
    await wardsNursingSurgeryApi.completeSurgery("s-1", { post_op_notes: "Done" });
    expect(api.get).toHaveBeenCalledTimes(5);
    expect(api.post).toHaveBeenCalledTimes(7);
  });

  it("pharmacyApi and diagnosticsApi cover FEFO, lab reporting, and radiology", async () => {
    await pharmacyApi.getLowStockMedicines();
    await pharmacyApi.getExpiringSoonMedicines(30);
    await pharmacyApi.listBatches();
    await pharmacyApi.dispensePrescription("rx-1", {});
    await diagnosticsApi.listLabCatalog();
    await diagnosticsApi.collectLabSample("lo-1");
    await diagnosticsApi.verifyLabOrder("lo-1");
    await diagnosticsApi.finalizeRadiologyReport("ro-1", { impression: "Normal" });
    expect(api.get).toHaveBeenCalledTimes(4);
    expect(api.post).toHaveBeenCalledTimes(4);
  });

  it("financeApi, inventoryApi, hrApi, adminApi, patientsApi, and aiServiceApi invoke all endpoints", async () => {
    await patientsApi.getMyProfile();
    await patientsApi.listDocuments();
    await financeApi.issueInvoice("inv-1");
    await financeApi.recordPayment("inv-1", { amount: "500.00", payment_method: "CARD" });
    await financeApi.submitClaim("clm-1");
    await financeApi.adjudicateClaim("clm-1", { decision: "APPROVED", approved_amount: "500.00" });
    await inventoryApi.getLowStockItems();
    await inventoryApi.submitPurchaseOrder("po-1");
    await inventoryApi.approvePurchaseOrder("po-1");
    await inventoryApi.receiveGoods("po-1");
    await hrApi.generatePayslips("run-1");
    await hrApi.approveAndPayPayroll("run-1");
    await adminApi.listConfigurations();
    await adminApi.markAllNotificationsRead();
    await adminApi.resolveSecurityAlert("al-1");
    await aiServiceApi.getHealth();
    await aiServiceApi.trainModels();
    await aiServiceApi.predictNoShow({
      age: 35,
      lead_time_days: 5,
      previous_noshows: 0,
      previous_visits: 2,
      distance_km: 4.5,
      sms_reminder_sent: true,
      insurance_active: true,
    });
    expect(api.get).toHaveBeenCalled();
    expect(api.post).toHaveBeenCalled();
    expect(aiApi.get).toHaveBeenCalled();
    expect(aiApi.post).toHaveBeenCalled();
  });
});

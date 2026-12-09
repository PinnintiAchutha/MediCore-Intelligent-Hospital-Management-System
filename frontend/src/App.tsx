import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./auth/AuthContext";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { AppShell } from "./layouts/AppShell";
import { LoginPage } from "./pages/auth/LoginPage";
import { RegisterPage } from "./pages/auth/RegisterPage";
import { RoleDashboardPage } from "./pages/dashboards/RoleDashboardPage";
import { PatientsPage } from "./pages/clinical/PatientsPage";
import { EmrPage } from "./pages/clinical/EmrPage";
import { DoctorsPage } from "./pages/clinical/DoctorsPage";
import { AppointmentsPage } from "./pages/clinical/AppointmentsPage";
import { EncountersPage } from "./pages/clinical/EncountersPage";
import { EmergencyPage } from "./pages/clinical/EmergencyPage";
import { WardsNursingPage } from "./pages/clinical/WardsNursingPage";
import { BedBoardPage } from "./pages/clinical/BedBoardPage";
import { SurgeryPage } from "./pages/clinical/SurgeryPage";
import { PharmacyPage } from "./pages/ancillary/PharmacyPage";
import { LaboratoryPage } from "./pages/ancillary/LaboratoryPage";
import { RadiologyPage } from "./pages/ancillary/RadiologyPage";
import { BillingPage } from "./pages/operations/BillingPage";
import { InventoryPage } from "./pages/operations/InventoryPage";
import { HrPage } from "./pages/operations/HrPage";
import { ShiftRosterPage } from "./pages/operations/ShiftRosterPage";
import { AiIntelligencePage } from "./pages/intelligence/AiIntelligencePage";
import { AnalyticsReportsPage } from "./pages/intelligence/AnalyticsReportsPage";
import { CohortAnalyticsPage } from "./pages/intelligence/CohortAnalyticsPage";
import { PharmacySafetyConsole } from "./pages/ancillary/PharmacySafetyConsole";
import { LabAndImagingWorkbench } from "./pages/ancillary/LabAndImagingWorkbench";
import { TriageAcuityConsole } from "./pages/clinical/TriageAcuityConsole";
import { IpdChartConsole } from "./pages/clinical/IpdChartConsole";
import { ClinicalCalculatorsPage } from "./pages/clinical/ClinicalCalculatorsPage";
import { InsuranceClaimsConsole } from "./pages/operations/InsuranceClaimsConsole";
import { ProcurementConsole } from "./pages/operations/ProcurementConsole";
import { PayrollConsole } from "./pages/operations/PayrollConsole";
import { DoctorScheduleBuilderPage } from "./pages/operations/DoctorScheduleBuilderPage";
import { ReceivablesAgingPage } from "./pages/operations/ReceivablesAgingPage";
import { PatientChart360Page } from "./pages/clinical/PatientChart360Page";
import { ExecutiveTelemetryPage } from "./pages/intelligence/ExecutiveTelemetryPage";
import { PatientFlowFunnelPage } from "./pages/intelligence/PatientFlowFunnelPage";
import { DataIntegrityPage } from "./pages/admin/DataIntegrityPage";
import { RbacMatrixPage } from "./pages/admin/RbacMatrixPage";
import { ComplianceReadinessPage } from "./pages/admin/ComplianceReadinessPage";
import { HospitalsAdminPage } from "./pages/admin/HospitalsAdminPage";
import { NotificationsCenterPage } from "./pages/admin/NotificationsCenterPage";
import { SystemSettingsPage } from "./pages/admin/SystemSettingsPage";
import { SecurityAuditPage } from "./pages/admin/SecurityAuditPage";
import { PatientPortalPage } from "./pages/portals/PatientPortalPage";
import { DoctorPortalPage } from "./pages/portals/DoctorPortalPage";
import { ProfileSecurityPage } from "./pages/auth/ProfileSecurityPage";

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-600">
        Loading MediCore workspace...
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
};

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <AppShell />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<RoleDashboardPage />} />
        <Route path="patients" element={<PatientsPage />} />
        <Route path="emr" element={<EmrPage />} />
        <Route path="doctors" element={<DoctorsPage />} />
        <Route path="appointments" element={<AppointmentsPage />} />
        <Route path="encounters" element={<EncountersPage />} />
        <Route path="emergency" element={<EmergencyPage />} />
        <Route path="wards-nursing" element={<WardsNursingPage />} />
        <Route path="bed-board" element={<BedBoardPage />} />
        <Route path="surgery" element={<SurgeryPage />} />
        <Route path="pharmacy" element={<PharmacyPage />} />
        <Route path="laboratory" element={<LaboratoryPage />} />
        <Route path="radiology" element={<RadiologyPage />} />
        <Route path="billing" element={<BillingPage />} />
        <Route path="inventory" element={<InventoryPage />} />
        <Route path="hr" element={<HrPage />} />
        <Route path="shift-roster" element={<ShiftRosterPage />} />
        <Route path="ai-intelligence" element={<AiIntelligencePage />} />
        <Route path="reports" element={<AnalyticsReportsPage />} />
        <Route path="executive-telemetry" element={<ExecutiveTelemetryPage />} />
        <Route path="patient-flow" element={<PatientFlowFunnelPage />} />
        <Route path="cohort-analytics" element={<CohortAnalyticsPage />} />
        <Route path="clinical-calculators" element={<ClinicalCalculatorsPage />} />
        <Route path="admin/integrity" element={<DataIntegrityPage />} />
        <Route path="pharmacy-abc" element={<PharmacySafetyConsole />} />
        <Route path="lab-imaging-workbench" element={<LabAndImagingWorkbench />} />
        <Route path="triage-console" element={<TriageAcuityConsole />} />
        <Route path="ipd-chart" element={<IpdChartConsole />} />
        <Route path="insurance-claims" element={<InsuranceClaimsConsole />} />
        <Route path="procurement" element={<ProcurementConsole />} />
        <Route path="payroll-console" element={<PayrollConsole />} />
        <Route path="doctor-schedules" element={<DoctorScheduleBuilderPage />} />
        <Route path="receivables-aging" element={<ReceivablesAgingPage />} />
        <Route path="patients/:id" element={<PatientChart360Page />} />
        <Route path="notifications" element={<NotificationsCenterPage />} />
        <Route path="portal/patient" element={<PatientPortalPage />} />
        <Route path="portal/doctor" element={<DoctorPortalPage />} />
        <Route path="profile" element={<ProfileSecurityPage />} />
        <Route path="admin/hospitals" element={<HospitalsAdminPage />} />
        <Route path="admin/settings" element={<SystemSettingsPage />} />
        <Route path="admin/rbac-matrix" element={<RbacMatrixPage />} />
        <Route path="admin/compliance" element={<ComplianceReadinessPage />} />
        <Route path="admin/security" element={<SecurityAuditPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </ErrorBoundary>
  );
}

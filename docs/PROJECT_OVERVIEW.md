# MediCore – Project Overview

## 1. Vision & Scope
MediCore is an enterprise-grade, multi-hospital healthcare operations and clinical management platform designed to run cleanly in both local self-hosted environments and containerized cloud deployments **without any paid third-party AI APIs or external service dependencies**.

## 2. Coverage Across All 50 Required Modules
| # | Module | Implementation App / Service |
| --- | --- | --- |
| 1 | Authentication & Authorization | `apps.accounts` (JWT, MFA, RBAC, Session tracking) |
| 2 | Multi-Hospital Management | `apps.hospitals.Hospital` + `HospitalTenantQuerysetMixin` |
| 3 | Hospital Administration | `apps.hospitals` + `RoleDashboardPage` |
| 4 | Patient Registration & Management | `apps.patients.Patient`, `PatientDocument` |
| 5 | Electronic Medical Records (EMR) | `apps.emr` (`MedicalRecord`, `VitalSign`, `Allergy`, `Diagnosis`, `ClinicalNote`) |
| 6 | Doctor Management | `apps.doctors` (`Doctor`, `DoctorSchedule`) |
| 7 | Department Management | `apps.hospitals.Department` |
| 8 | Appointment Scheduling | `apps.appointments` (`Appointment`, `AppointmentQueue`) |
| 9 | OPD Management | `apps.opd.OPDVisit` |
| 10 | IPD Management | `apps.ipd` (`IPDAdmission`, `IPDRoundNote`) |
| 11–12 | Emergency & Triage Management | `apps.emergency` (`EmergencyVisit`, `TriageAssessment`) |
| 13–14 | Ward Management & Bed Allocation | `apps.wards` (`Ward`, `Bed`, `BedAllocation`) |
| 15 | Nursing Management | `apps.nursing` (`NursingCarePlan`, `MedicationAdministration`, `NursingShiftHandover`) |
| 16–18 | Pharmacy, Medicine Inventory & Prescriptions | `apps.pharmacy` (`Medicine`, `MedicineBatch`, `Prescription`, `PrescriptionItem`, `PharmacyDispense`) |
| 19–20 | Laboratory & Lab Report Generation | `apps.laboratory` (`LabTestCatalog`, `LabOrder`, `LabResult`, ReportLab PDF generator) |
| 21–22 | Radiology & Imaging Records | `apps.radiology` (`RadiologyOrder`, `ImagingRecord`) |
| 23–24 | Billing & Payment Recording | `apps.billing` (`Invoice`, `InvoiceLineItem`, `Payment`) |
| 25–26 | Insurance & Claims | `apps.insurance` (`InsuranceProvider`, `InsurancePolicy`, `InsuranceClaim`) |
| 27–29 | Inventory, Suppliers & Procurement | `apps.inventory` (`Supplier`, `InventoryItem`, `PurchaseOrder`, `PurchaseOrderItem`, `StockTransaction`) |
| 30–34 | Staff, HR, Attendance, Shifts & Payroll | `apps.hr` (`StaffProfile`, `ShiftSchedule`, `AttendanceRecord`, `PayrollRun`, `Payslip`) |
| 35–36 | Operation Theatre & Surgery Scheduling | `apps.surgery` (`OperationTheatre`, `SurgerySchedule`) |
| 37 | Discharge Management | `apps.ipd.DischargeSummary` (finalization releases bed) |
| 38 | Patient Portal | `apps.patients.PatientViewSet.portal_summary` & patient-scoped RBAC |
| 39 | Doctor Portal | `apps.doctors.DoctorViewSet.portal_summary` & Doctor dashboard |
| 40 | Notification Management | `apps.notifications` (`Notification`, `NotificationTemplate`) |
| 41 | Audit Logging | `apps.audit.AuditLog` + `RequestAuditMiddleware` |
| 42 | Reporting & Analytics | `apps.analytics` (`AnalyticsDashboardView`, `ExportCSVView`, `ReportSnapshot`) |
| 43 | AI Hospital Demand Forecasting | `ai_service` (`/api/v1/ai/forecast/admissions`) |
| 44 | Appointment No-Show Prediction | `ai_service` (`/api/v1/ai/predict/noshow`) |
| 45 | Medicine Demand Forecasting | `ai_service` (`/api/v1/ai/forecast/medicine`) |
| 46 | OCR Document Intelligence | `ai_service` (`/api/v1/ai/ocr/extract`) |
| 47 | Hospital Resource Optimization | `ai_service` (`/api/v1/ai/optimize/resources`) |
| 48 | Administrative Analytics | `apps.analytics.services.build_dashboard_payload` |
| 49 | Security Monitoring | `apps.audit.SecurityAlert` + lockout/anomaly detection |
| 50 | System Configuration | `apps.hospitals.SystemConfiguration` |

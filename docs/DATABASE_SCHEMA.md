# MediCore – Database Schema Reference

MediCore uses **59 relational database tables** (Django ORM models across 22 apps), targeting **PostgreSQL 16** in production/Docker and **SQLite** in local development/test modes.

## Common Column Conventions
- `id`: `UUID` primary key (`uuid4`)
- `hospital_id`: `UUID` foreign key to `medicore_hospitals` (present on all tenant-scoped tables)
- `created_at`, `updated_at`: UTC timestamps
- `is_active`: Soft-deletion boolean (`True` by default)

## Complete Table Inventory by Domain
1. **Identity & RBAC (`apps.accounts`)**: `medicore_users`, `medicore_user_sessions`, `medicore_role_permission_policies`
2. **Multi-Hospital & Config (`apps.hospitals`)**: `medicore_hospitals`, `medicore_departments`, `medicore_system_configurations`
3. **Patients & Portal (`apps.patients`)**: `medicore_patients` (`national_id_encrypted` Fernet field), `medicore_patient_documents`
4. **Electronic Medical Records (`apps.emr`)**: `medicore_medical_records`, `medicore_vital_signs` (auto-BMI + `is_abnormal`), `medicore_allergies`, `medicore_diagnoses`, `medicore_clinical_notes` (signed immutability)
5. **Doctors (`apps.doctors`)**: `medicore_doctors`, `medicore_doctor_schedules`
6. **Appointments (`apps.appointments`)**: `medicore_appointments`, `medicore_appointment_queues`
7. **OPD (`apps.opd`)**: `medicore_opd_visits`
8. **IPD & Discharge (`apps.ipd`)**: `medicore_ipd_admissions`, `medicore_ipd_round_notes`, `medicore_discharge_summaries`
9. **Emergency & Triage (`apps.emergency`)**: `medicore_emergency_visits`, `medicore_triage_assessments`
10. **Wards & Beds (`apps.wards`)**: `medicore_wards`, `medicore_beds`, `medicore_bed_allocations`
11. **Nursing (`apps.nursing`)**: `medicore_nursing_care_plans`, `medicore_medication_administrations`, `medicore_nursing_shift_handovers`
12. **Pharmacy (`apps.pharmacy`)**: `medicore_medicines`, `medicore_medicine_batches`, `medicore_prescriptions`, `medicore_prescription_items`, `medicore_pharmacy_dispenses`
13. **Laboratory (`apps.laboratory`)**: `medicore_lab_test_catalog`, `medicore_lab_orders`, `medicore_lab_results`
14. **Radiology (`apps.radiology`)**: `medicore_radiology_orders`, `medicore_imaging_records`
15. **Billing & Payments (`apps.billing`)**: `medicore_invoices`, `medicore_invoice_line_items`, `medicore_payments`
16. **Insurance (`apps.insurance`)**: `medicore_insurance_providers`, `medicore_insurance_policies`, `medicore_insurance_claims`
17. **Inventory & Procurement (`apps.inventory`)**: `medicore_suppliers`, `medicore_inventory_items`, `medicore_purchase_orders`, `medicore_purchase_order_items`, `medicore_stock_transactions`
18. **HR & Payroll (`apps.hr`)**: `medicore_staff_profiles` (`bank_account_encrypted`), `medicore_shift_schedules`, `medicore_attendance_records`, `medicore_payroll_runs`, `medicore_payslips`
19. **Surgery & OT (`apps.surgery`)**: `medicore_operation_theatres`, `medicore_surgery_schedules`
20. **Notifications (`apps.notifications`)**: `medicore_notifications`, `medicore_notification_templates`
21. **Audit & Security (`apps.audit`)**: `medicore_audit_logs`, `medicore_security_alerts`
22. **Analytics & AI Tracking (`apps.analytics`)**: `medicore_report_snapshots`, `medicore_ai_forecast_runs`

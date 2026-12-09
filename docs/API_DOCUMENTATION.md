# MediCore – API Documentation

Interactive OpenAPI 3.0 Swagger UI is served at `GET /api/docs/` and schema JSON at `GET /api/schema/` on the Django backend (`http://localhost:8000`). FastAPI AI OpenAPI docs are served at `http://localhost:8001/docs`.

## Authentication
Obtain JWT access/refresh tokens via `POST /api/v1/auth/login/` and pass `Authorization: Bearer <access_token>`.

## Core REST Endpoints (180+ Endpoints Across 22 Apps)
- **Auth (`/api/v1/auth/`)**: `register/`, `login/`, `refresh/`, `logout/`, `me/`, `change-password/`, `mfa/`, `users/`, `users/{id}/unlock/`, `sessions/`, `policies/`
- **Hospitals (`/api/v1/hospitals/`)**: `hospitals/`, `hospitals/{id}/overview/`, `departments/`, `configurations/`
- **Patients (`/api/v1/patients/`)**: `patients/`, `patients/my_profile/`, `patients/portal_summary/`, `documents/`
- **EMR (`/api/v1/emr/`)**: `medical-records/`, `medical-records/patient_timeline/`, `vitals/`, `allergies/`, `diagnoses/`, `clinical-notes/`, `clinical-notes/{id}/sign/`
- **Doctors (`/api/v1/doctors/`)**: `doctors/`, `doctors/portal_summary/`, `schedules/`
- **Appointments (`/api/v1/appointments/`)**: `appointments/`, `appointments/{id}/check_in/`, `start/`, `complete/`, `cancel/`, `mark_noshow/`, `queues/`
- **OPD (`/api/v1/opd/`)**: `visits/`, `visits/{id}/start_consultation/`, `complete_consultation/`
- **IPD (`/api/v1/ipd/`)**: `admissions/`, `round-notes/`, `discharge-summaries/`, `discharge-summaries/{id}/finalize/`
- **Emergency (`/api/v1/emergency/`)**: `visits/`, `triage/`
- **Wards (`/api/v1/wards/`)**: `wards/`, `beds/`, `beds/{id}/allocate/`, `release/`, `mark_clean/`, `beds/occupancy_summary/`, `allocations/`
- **Nursing (`/api/v1/nursing/`)**: `care-plans/`, `medications/`, `medications/{id}/administer/`, `hold/`, `handovers/`, `handovers/{id}/acknowledge/`
- **Pharmacy (`/api/v1/pharmacy/`)**: `medicines/`, `medicines/low_stock/`, `medicines/expiring_soon/`, `batches/`, `prescriptions/`, `prescriptions/{id}/dispense/`, `prescription-items/`, `dispenses/`
- **Laboratory (`/api/v1/laboratory/`)**: `catalog/`, `orders/`, `orders/{id}/collect_sample/`, `submit_result/`, `verify/`, `download_report/`, `results/`
- **Radiology (`/api/v1/radiology/`)**: `orders/`, `orders/{id}/schedule/`, `complete_imaging/`, `finalize_report/`, `records/`
- **Billing (`/api/v1/billing/`)**: `invoices/`, `invoices/{id}/issue/`, `record_payment/`, `invoices/summary/`, `line-items/`, `payments/`
- **Insurance (`/api/v1/insurance/`)**: `providers/`, `policies/`, `claims/`, `claims/{id}/submit/`, `adjudicate/`
- **Inventory (`/api/v1/inventory/`)**: `suppliers/`, `items/`, `items/low_stock/`, `purchase-orders/`, `purchase-orders/{id}/submit/`, `approve/`, `receive_goods/`, `purchase-order-items/`, `transactions/`
- **HR & Payroll (`/api/v1/hr/`)**: `staff/`, `shifts/`, `attendance/`, `payroll-runs/`, `payroll-runs/{id}/generate_payslips/`, `approve_and_pay/`, `payslips/`
- **Surgery (`/api/v1/surgery/`)**: `theatres/`, `schedules/`, `schedules/{id}/complete_pre_op/`, `start_surgery/`, `complete_surgery/`
- **Notifications (`/api/v1/notifications/`)**: `/`, `unread_count/`, `mark_read/`, `mark_all_read/`, `templates/`
- **Audit & Security (`/api/v1/audit/`)**: `logs/`, `security-alerts/`, `security-alerts/{id}/resolve/`, `security-alerts/summary/`
- **Analytics (`/api/v1/analytics/`)**: `dashboard/`, `export-csv/`, `ai-proxy/`, `reports/`, `ai-runs/`
- **AI Microservice (`http://localhost:8001/api/v1/ai/`)**: `health`, `models`, `train`, `forecast/admissions`, `predict/noshow`, `forecast/medicine`, `ocr/extract`, `optimize/resources`

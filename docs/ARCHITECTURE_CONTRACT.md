# MediCore – Architecture & Shared API Contract

## 1. System Topology
- **Backend Core (`backend/`)**: Django 6 + DRF + SimpleJWT + Celery + DRF-Spectacular (`/api/schema/`, `/api/docs/`).
- **AI/ML & OCR Microservice (`ai_service/`)**: FastAPI + Pydantic v2 + Scikit-learn + Pandas + NumPy + OpenCV + Tesseract OCR (with PyMuPDF/Pillow fallback) + Joblib. Runs independently on port `8001` (`/api/v1/ai/*`).
- **Frontend SPA (`frontend/`)**: React 18 + TypeScript + Vite + Tailwind CSS + Recharts.

## 2. Canonical Roles (`apps.accounts.models.UserRole`)
- `super_admin`
- `hospital_admin`
- `doctor`
- `nurse`
- `receptionist`
- `pharmacist`
- `lab_tech`
- `accountant`
- `hr_manager`
- `patient`

## 3. Shared Model Conventions
- All primary keys use `UUIDField(primary_key=True, default=uuid.uuid4, editable=False)`.
- `TimeStampedModel`: `created_at`, `updated_at`, `is_active`.
- `HospitalScopedModel(TimeStampedModel)`: adds `hospital = ForeignKey("hospitals.Hospital", on_delete=models.CASCADE, db_index=True)`.
- Multi-hospital isolation: non-`super_admin` users are automatically filtered to `request.user.hospital_id` unless explicitly permitted.
- Pagination: DRF `StandardResultsSetPagination` (`page`, `page_size` up to 100, returns `{count, next, previous, results}`).

## 4. API Route Prefixes (`/api/v1/...`)
- `/api/v1/auth/` — Register, Login, Refresh, Logout, Me, MFA setup/verify, Users, Sessions
- `/api/v1/hospitals/` — Hospitals, Departments, System Config
- `/api/v1/patients/` — Patients, Documents, Patient Portal summary
- `/api/v1/emr/` — Medical Records, Vitals, Allergies, Diagnoses, Clinical Notes
- `/api/v1/doctors/` — Doctors, Schedules, Doctor Portal summary
- `/api/v1/appointments/` — Appointments, Queue tokens, Check-in/Cancel/Complete
- `/api/v1/opd/` — OPD Visits, Consultations
- `/api/v1/ipd/` — IPD Admissions, Round Notes, Discharge Summaries
- `/api/v1/emergency/` — Emergency Visits, Triage Assessments
- `/api/v1/wards/` — Wards, Beds, Bed Allocations
- `/api/v1/nursing/` — Care Plans, Medication Administrations (MAR), Shift Handovers
- `/api/v1/pharmacy/` — Medicines, Batches, Prescriptions, Dispensing
- `/api/v1/laboratory/` — Lab Test Catalog, Lab Orders, Lab Results & PDF Report
- `/api/v1/radiology/` — Radiology Orders, Imaging Records
- `/api/v1/billing/` — Invoices, Line Items, Payments, Refunds
- `/api/v1/insurance/` — Insurance Providers, Policies, Claims
- `/api/v1/inventory/` — Suppliers, Inventory Items, Purchase Orders, Stock Transactions
- `/api/v1/hr/` — Staff Profiles, Shifts, Attendance, Payroll Runs, Payslips
- `/api/v1/surgery/` — Operation Theatres, Surgery Schedules
- `/api/v1/notifications/` — Notifications, Templates, Mark read
- `/api/v1/audit/` — Audit Logs, Security Alerts
- `/api/v1/analytics/` — Executive, Clinical, Financial, Operational, AI Proxy & Report Snapshots

## 5. AI Service Endpoints (`http://localhost:8001/api/v1/ai/...`)
- `GET /api/v1/ai/health`
- `GET /api/v1/ai/models` — Model registry, accuracy metrics, feature importance, limitations
- `POST /api/v1/ai/train` — Retrain synthetic models locally
- `POST /api/v1/ai/forecast/admissions` — Hospital admission & bed occupancy forecast
- `POST /api/v1/ai/predict/noshow` — Appointment no-show risk prediction
- `POST /api/v1/ai/forecast/medicine` — Medicine consumption & reorder forecast
- `POST /api/v1/ai/ocr/extract` — Document OCR + medical document classification
- `POST /api/v1/ai/optimize/resources` — Department workload, patient flow & bed/staff optimization

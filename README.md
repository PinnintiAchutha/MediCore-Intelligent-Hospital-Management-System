# MediCore – Intelligent Enterprise Hospital Management System

**MediCore** is a full-stack, multi-hospital, production-oriented healthcare management platform combining:
- **Django 6 + Django REST Framework + Celery** core clinical & operational backend (22 domain apps, 59 database models/tables, 180+ REST API endpoints).
- **FastAPI + Scikit-learn + Pandas + OpenCV + Tesseract OCR + Joblib** standalone local AI/ML & document intelligence microservice (zero external API keys).
- **React 18 + TypeScript + Tailwind CSS + Recharts** enterprise role-based single-page application featuring 10 specialized role dashboards.

## Key Features (50 Modules)
- **Identity & Multi-Hospital Governance**: JWT auth with refresh rotation/blacklisting, TOTP MFA, brute-force lockout & security alerts, 10-role RBAC, multi-hospital tenant isolation, departments, system configuration, and immutable-intent audit trails.
- **Clinical Care**: Patient registration (auto-MRN, Fernet-encrypted national IDs), EMR (vitals with auto-BMI & abnormal flags, allergies, ICD-10 diagnoses, signable immutable SOAP notes), Doctor directory & schedules, Appointment scheduling & queue tokens, OPD consultations, IPD admissions/rounds/discharge summaries, Emergency intake & ESI 1–5 triage, Wards & bed lifecycle, Nursing care plans/MAR/shift handovers, Operation Theatre & surgery scheduling.
- **Ancillary & Diagnostics**: Pharmacy formulary with FEFO batch dispensing, low-stock & expiry alerts; Laboratory catalog, specimen barcodes, result verification, and ReportLab PDF lab reports; Radiology modality orders & imaging records.
- **Finance, Supply Chain & HR**: Billing invoices, partial/full payments, insurance providers/policies/claims adjudication, suppliers, inventory stock transactions, purchase orders (approve & receive goods), staff directory (encrypted masked bank accounts), shift roster, attendance hours, and payroll generation.
- **Local AI/ML & OCR**: Admission & bed occupancy forecasting, appointment no-show risk prediction, medicine demand forecasting, OpenCV/OCR medical document extraction & TF-IDF classification, and department resource optimization — all locally trained on synthetic datasets with accuracy metrics, feature importance, limitations, and clinical safety guardrails.

## Quick Start (Local Development)
### 1. Backend (Django)
```bash
cd backend
python manage.py migrate
python manage.py seed_synthetic_data
python manage.py runserver 8000
```
API Docs: `http://localhost:8000/api/docs/`

### 2. AI/ML & OCR Service (FastAPI)
```bash
cd ai_service
uvicorn app.main:app --host 0.0.0.0 --port 8001
```
AI Docs: `http://localhost:8001/docs`

### 3. Frontend (React + TypeScript)
```bash
cd frontend
npm install
npm run dev
```
App URL: `http://localhost:5173`

## Seeded Demo Accounts (Password: `MediCore@2026!`)
| Role | Email |
| --- | --- |
| Super Admin | `superadmin@medicore.local` |
| Hospital Admin | `admin@medicore.local` |
| Doctor | `doctor@medicore.local` |
| Nurse | `nurse@medicore.local` |
| Receptionist | `reception@medicore.local` |
| Pharmacist | `pharmacist@medicore.local` |
| Lab Tech | `lab@medicore.local` |
| Accountant | `accountant@medicore.local` |
| HR Manager | `hr@medicore.local` |
| Patient | `patient@medicore.local` |

## Documentation Index
- [PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md)
- [SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md)
- [DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md)
- [API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md)
- [SECURITY_DOCUMENTATION.md](docs/SECURITY_DOCUMENTATION.md)
- [AI_MODEL_DOCUMENTATION.md](docs/AI_MODEL_DOCUMENTATION.md)
- [INSTALLATION_GUIDE.md](docs/INSTALLATION_GUIDE.md)
- [DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md)
- [TESTING_GUIDE.md](docs/TESTING_GUIDE.md)
- [CONTRIBUTING.md](docs/CONTRIBUTING.md)
- [CHANGELOG.md](docs/CHANGELOG.md)
- [DEVELOPMENT_PROGRESS.md](docs/DEVELOPMENT_PROGRESS.md)
- [FINAL_PROJECT_REPORT.md](docs/FINAL_PROJECT_REPORT.md)

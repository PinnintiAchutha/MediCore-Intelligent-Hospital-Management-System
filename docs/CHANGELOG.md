# Changelog

## [1.0.0] – 2026-12-09
### Added
- **Core Platform**: Django 6 + DRF multi-hospital architecture, JWT auth with rotation/blacklisting, RFC 6238 TOTP MFA, brute-force lockout, Fernet field encryption, RBAC across 10 roles, AuditLog middleware, and SecurityAlert monitoring.
- **Clinical & Ancillary Modules (50 Modules / 22 Apps / 59 Tables)**: Hospitals, Departments, System Config, Patients & Portal, EMR (Vitals, Allergies, Diagnoses, SOAP Clinical Notes), Doctors & Schedules, Appointments & Queue, OPD, IPD & Discharge Summaries, Emergency & ESI Triage, Wards & Beds, Nursing MAR/CarePlans/Handovers, Pharmacy FEFO Dispensing, Laboratory & ReportLab PDF Reports, Radiology & Imaging, Billing & Payments, Insurance & Claims, Inventory/Suppliers/Procurement, Staff/HR/Shifts/Attendance/Payroll, Operation Theatres & Surgery, Notifications, and Role-Aware Analytics & CSV Exports.
- **Local AI/ML & OCR Microservice**: FastAPI service with synthetic dataset generators, Joblib-persisted Scikit-learn pipelines (admission/bed forecasting, no-show risk prediction, medicine demand forecasting, TF-IDF medical document classifier), OpenCV + Tesseract/PyMuPDF OCR extraction, resource optimization analytics, and clinical safety guardrails.
- **Enterprise Frontend**: React 18 + TypeScript + Tailwind CSS + Recharts SPA with 10 role dashboards and full CRUD/workflow screens.
- **DevOps & Quality**: Dockerfiles, `docker-compose.yml`, GitHub Actions CI, 500+ automated tests, and full technical documentation.

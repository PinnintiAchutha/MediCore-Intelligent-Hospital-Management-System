# MediCore – System Architecture

## 1. High-Level Topology
```
┌────────────────────────────────────────────────────────┐
│           React 18 + TypeScript + Tailwind SPA         │
│    10 Role Dashboards │ Recharts │ DataTable │ Forms   │
└──────────────┬───────────────────────────┬─────────────┘
               │ /api/v1/* (JWT)           │ /api/v1/ai/*
               ▼                           ▼
┌──────────────────────────────┐  ┌─────────────────────────────┐
│  Django 6 + DRF Core API     │  │  FastAPI AI/ML & OCR Service │
│  • 22 Domain Apps            │  │  • Scikit-learn Pipelines    │
│  • 59 DB Tables              │  │  • OpenCV + Tesseract/PyMuPDF│
│  • Fernet Field Encryption   │  │  • Joblib Model Registry     │
│  • Audit & Security Middleware│ │  • Clinical Safety Guardrails│
│  • Celery Async Worker       │  └─────────────────────────────┘
└──────────────┬───────────────┘
               │
       ┌───────┴───────┐
       ▼               ▼
┌────────────┐  ┌────────────┐
│ PostgreSQL │  │   Redis    │
│ (or SQLite │  │ (or Eager  │
│  local dev)│  │  In-Memory)│
└────────────┘  └────────────┘
```

## 2. Multi-Hospital Tenancy Model
- Every operational model inherits `HospitalScopedModel` (`id: UUID`, `hospital: FK`, `created_at`, `updated_at`, `is_active`).
- `HospitalTenantQuerysetMixin` automatically filters all querysets by `request.user.hospital_id` unless the actor is `super_admin`.
- Users with role `patient` are further constrained to records whose `patient.user_id == request.user.id`.

## 3. Inter-Service Integration
- Django `apps.analytics.views.AIProxyView` proxies allowlisted AI endpoints (`forecast/admissions`, `predict/noshow`, `forecast/medicine`, `optimize/resources`, `ocr/extract`, `train`, `models`, `health`) to FastAPI (`AI_SERVICE_URL`), records each inference run in `AIForecastRun`, and handles offline timeouts gracefully.
- All business-critical state transitions (pharmacy FEFO dispensing, bed allocation/release, invoice payment recording, PO goods receipt, discharge finalization) execute inside `django.db.transaction.atomic` with `select_for_update()` row locking where supported.

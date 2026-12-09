# MediCore – Deployment Guide

## 1. Containerized Deployment (Docker Compose)
```bash
cp .env.example .env
# Set strong DJANGO_SECRET_KEY, POSTGRES_PASSWORD, FIELD_ENCRYPTION_KEY, and AI_SERVICE_SHARED_SECRET
docker compose up --build -d
```

### Services Provisioned
- `postgres`: PostgreSQL 16 with persistent volume `medicore_pgdata`
- `redis`: Redis 7 broker and result backend
- `backend`: Django 6 + DRF (`:8000`)
- `celery_worker`: Celery asynchronous worker (`config.celery`)
- `ai_service`: FastAPI + Scikit-learn + OpenCV + Tesseract OCR (`:8001`)
- `frontend`: Nginx serving production Vite React build + reverse proxy (`:3000`)

## 2. Production Hardening Checklist
- Set `DJANGO_ENV=production` (`config.settings.production`) and `DJANGO_DEBUG=false`.
- Generate a 32-byte URL-safe base64 `FIELD_ENCRYPTION_KEY` via `Fernet.generate_key()`.
- Restrict `DJANGO_ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS` to production domains.
- Schedule automated `python manage.py backup_db` snapshots to encrypted off-site storage.

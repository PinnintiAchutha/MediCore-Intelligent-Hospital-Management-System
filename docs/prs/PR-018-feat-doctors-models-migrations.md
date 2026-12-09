# PR #018: feat(doctors): implement domain models, migrations, and admin registry

**Branch:** `feat/doctors-models-migrations` -> `main`  
**Category:** `feat(doctors)`  
**Remote GitHub Status:** Prepared locally as an independently reviewable feature branch (remote push not executed without GitHub remote/auth).

## Problem Description
Part of the MediCore Enterprise Hospital Management System roadmap requiring modular delivery of: Database schema, initial migrations, and Django Admin setup for physician credentialing, weekly schedules, and doctor portal.

## Implementation Summary
Database schema, initial migrations, and Django Admin setup for physician credentialing, weekly schedules, and doctor portal.

## Files Changed (6)
- `backend/apps/doctors/__init__.py`
- `backend/apps/doctors/admin.py`
- `backend/apps/doctors/apps.py`
- `backend/apps/doctors/models.py`
- `backend/apps/doctors/migrations/0001_initial.py`
- `backend/apps/doctors/migrations/__init__.py`

## Tests Performed
- Backend verification: `cd backend; python -m pytest tests/`
- AI microservice verification: `cd ai_service; python -m pytest tests/`
- Frontend type-check & test suite: `cd frontend; npm run build && npm test -- --run`
- Django system & migration checks: `python backend/manage.py check --settings=config.settings.test`

## Review Checklist
- [x] Scope strictly limited to coherent module changes
- [x] No secrets, credentials, or external paid API keys committed
- [x] Security & RBAC boundaries respected
- [x] Docstrings and inline comments preserved

## Known Limitations
- Executed locally without live remote GitHub repository or Docker daemon on Windows host.

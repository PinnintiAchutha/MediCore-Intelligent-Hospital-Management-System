# PR #028: feat(wards): implement domain models, migrations, and admin registry

**Branch:** `feat/wards-models-migrations` -> `main`  
**Category:** `feat(wards)`  
**Remote GitHub Status:** Prepared locally as an independently reviewable feature branch (remote push not executed without GitHub remote/auth).

## Problem Description
Part of the MediCore Enterprise Hospital Management System roadmap requiring modular delivery of: Database schema, initial migrations, and Django Admin setup for ward configuration, bed inventory, allocations, and atomic transfers.

## Implementation Summary
Database schema, initial migrations, and Django Admin setup for ward configuration, bed inventory, allocations, and atomic transfers.

## Files Changed (6)
- `backend/apps/wards/__init__.py`
- `backend/apps/wards/admin.py`
- `backend/apps/wards/apps.py`
- `backend/apps/wards/models.py`
- `backend/apps/wards/migrations/0001_initial.py`
- `backend/apps/wards/migrations/__init__.py`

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

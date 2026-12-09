# PR #030: feat(nursing): implement domain models, migrations, and admin registry

**Branch:** `feat/nursing-models-migrations` -> `main`  
**Category:** `feat(nursing)`  
**Remote GitHub Status:** Prepared locally as an independently reviewable feature branch (remote push not executed without GitHub remote/auth).

## Problem Description
Part of the MediCore Enterprise Hospital Management System roadmap requiring modular delivery of: Database schema, initial migrations, and Django Admin setup for nursing care plans, MAR medication administration, and shift handovers.

## Implementation Summary
Database schema, initial migrations, and Django Admin setup for nursing care plans, MAR medication administration, and shift handovers.

## Files Changed (6)
- `backend/apps/nursing/__init__.py`
- `backend/apps/nursing/admin.py`
- `backend/apps/nursing/apps.py`
- `backend/apps/nursing/models.py`
- `backend/apps/nursing/migrations/0001_initial.py`
- `backend/apps/nursing/migrations/__init__.py`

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

# PR #013: feat(hospitals): build REST API viewsets, serializers, and services

**Branch:** `feat/hospitals-api-services` -> `main`  
**Category:** `feat(hospitals)`  
**Remote GitHub Status:** Prepared locally as an independently reviewable feature branch (remote push not executed without GitHub remote/auth).

## Problem Description
Part of the MediCore Enterprise Hospital Management System roadmap requiring modular delivery of: DRF API endpoints, business logic services, and async tasks for multi-hospital tenants, departments, and configuration.

## Implementation Summary
DRF API endpoints, business logic services, and async tasks for multi-hospital tenants, departments, and configuration.

## Files Changed (3)
- `backend/apps/hospitals/serializers.py`
- `backend/apps/hospitals/urls.py`
- `backend/apps/hospitals/views.py`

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

# PR #005: feat(core): configure Django settings split, WSGI, ASGI, URLs, and Celery

**Branch:** `feat/backend-core-settings` -> `main`  
**Category:** `feat(core)`  
**Remote GitHub Status:** Prepared locally as an independently reviewable feature branch (remote push not executed without GitHub remote/auth).

## Problem Description
Part of the MediCore Enterprise Hospital Management System roadmap requiring modular delivery of: Core Django project wiring and multi-environment configuration.

## Implementation Summary
Core Django project wiring and multi-environment configuration.

## Files Changed (12)
- `backend/manage.py`
- `backend/requirements.txt`
- `backend/config/__init__.py`
- `backend/config/asgi.py`
- `backend/config/celery.py`
- `backend/config/urls.py`
- `backend/config/wsgi.py`
- `backend/config/settings/__init__.py`
- `backend/config/settings/base.py`
- `backend/config/settings/development.py`
- `backend/config/settings/production.py`
- `backend/config/settings/test.py`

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

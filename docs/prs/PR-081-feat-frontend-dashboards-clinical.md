# PR #081: feat(frontend): build Doctor, Nurse, and Receptionist operational dashboards

**Branch:** `feat/frontend-dashboards-clinical` -> `main`  
**Category:** `feat(frontend)`  
**Remote GitHub Status:** Prepared locally as an independently reviewable feature branch (remote push not executed without GitHub remote/auth).

## Problem Description
Part of the MediCore Enterprise Hospital Management System roadmap requiring modular delivery of: Clinical & front-desk live shift, census, and appointment queue dashboards.

## Implementation Summary
Clinical & front-desk live shift, census, and appointment queue dashboards.

## Files Changed (3)
- `frontend/src/pages/dashboards/roles/DoctorDashboard.tsx`
- `frontend/src/pages/dashboards/roles/NurseDashboard.tsx`
- `frontend/src/pages/dashboards/roles/ReceptionistDashboard.tsx`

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

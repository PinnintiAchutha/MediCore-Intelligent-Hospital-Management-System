# PR #078: feat(frontend): implement clinical calculators, formatters, validators, and analytics utils

**Branch:** `feat/frontend-utils-calculators` -> `main`  
**Category:** `feat(frontend)`  
**Remote GitHub Status:** Prepared locally as an independently reviewable feature branch (remote push not executed without GitHub remote/auth).

## Problem Description
Part of the MediCore Enterprise Hospital Management System roadmap requiring modular delivery of: NEWS2 scorer, Cockcroft-Gault CrCl, allergy cross-check, DSO, and client RBAC helpers.

## Implementation Summary
NEWS2 scorer, Cockcroft-Gault CrCl, allergy cross-check, DSO, and client RBAC helpers.

## Files Changed (5)
- `frontend/src/utils/analyticsHelpers.ts`
- `frontend/src/utils/clinicalCalculators.ts`
- `frontend/src/utils/formatters.ts`
- `frontend/src/utils/rbacPermissions.ts`
- `frontend/src/utils/validators.ts`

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

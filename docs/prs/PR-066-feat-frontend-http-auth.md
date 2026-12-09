# PR #066: feat(frontend): build Axios JWT refresh client and AuthContext provider

**Branch:** `feat/frontend-http-auth` -> `main`  
**Category:** `feat(frontend)`  
**Remote GitHub Status:** Prepared locally as an independently reviewable feature branch (remote push not executed without GitHub remote/auth).

## Problem Description
Part of the MediCore Enterprise Hospital Management System roadmap requiring modular delivery of: Token refresh interceptors, RBAC route guards, and AuthProvider session state.

## Implementation Summary
Token refresh interceptors, RBAC route guards, and AuthProvider session state.

## Files Changed (6)
- `frontend/src/App.tsx`
- `frontend/src/api/client.ts`
- `frontend/src/auth/AuthContext.tsx`
- `frontend/src/layouts/AppShell.tsx`
- `frontend/src/pages/auth/LoginPage.tsx`
- `frontend/src/pages/auth/ProfileSecurityPage.tsx`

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

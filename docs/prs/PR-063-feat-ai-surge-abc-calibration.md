# PR #063: feat(ai): add surge capacity simulator, ABC/VED engine, and calibration diagnostics

**Branch:** `feat/ai-surge-abc-calibration` -> `main`  
**Category:** `feat(ai)`  
**Remote GitHub Status:** Prepared locally as an independently reviewable feature branch (remote push not executed without GitHub remote/auth).

## Problem Description
Part of the MediCore Enterprise Hospital Management System roadmap requiring modular delivery of: Offline model drift/Brier checks, capacity surge simulation, and FastAPI endpoints.

## Implementation Summary
Offline model drift/Brier checks, capacity surge simulation, and FastAPI endpoints.

## Files Changed (12)
- `ai_service/app/main.py`
- `ai_service/app/services/__init__.py`
- `ai_service/app/services/analytics_insights.py`
- `ai_service/app/services/model_calibration.py`
- `ai_service/tests/conftest.py`
- `ai_service/tests/test_ai_edge_cases.py`
- `ai_service/tests/test_ai_service.py`
- `ai_service/tests/test_analytics_insights.py`
- `ai_service/tests/test_dataset_distributions_and_metrics.py`
- `ai_service/tests/test_ml_pipeline_regression_and_invariants.py`
- `ai_service/tests/test_model_calibration_and_service_endpoints.py`
- `ai_service/tests/test_ocr_entities_and_resource_optimizer_deep.py`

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

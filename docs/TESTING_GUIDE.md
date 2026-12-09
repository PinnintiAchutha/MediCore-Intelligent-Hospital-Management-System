# MediCore – Testing Guide

## 1. Backend Automated Tests (Pytest + Django)
```bash
cd backend
python -m pytest tests/ --cov=apps --cov=common --cov-report=term-missing
```

## 2. AI/ML & OCR Microservice Tests
```bash
python -m pytest ai_service/tests/ -v
```

## 3. Frontend Unit & Component Tests (Vitest)
```bash
cd frontend
npm test -- --run
```

## 4. End-to-End Tests (Playwright)
Start backend (`:8000`), AI service (`:8001`), and frontend (`:5173`), then run:
```bash
cd frontend
npx playwright test
```

## 5. Static Analysis & Formatting
```bash
python -m ruff check backend/ ai_service/
python -m black --check backend/ ai_service/
```

# MediCore – Installation Guide

## Prerequisites
- **Python 3.12+**
- **Node.js 20+** and **npm 10+**
- *(Optional for Production)* PostgreSQL 16, Redis 7, Docker & Docker Compose
- *(Optional for Native Image OCR)* `tesseract-ocr` system binary

## Local Setup (Zero External Dependencies)
### 1. Backend
```bash
cd backend
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_synthetic_data
python manage.py runserver 8000
```

### 2. AI/ML & OCR Microservice
```bash
cd ai_service
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8001
```

### 3. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` and use any seeded demo role button on the Login screen (`MediCore@2026!`).

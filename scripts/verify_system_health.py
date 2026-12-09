"""End-to-end workspace verification script for MediCore."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def check_artifacts() -> dict[str, object]:
    """Verify required enterprise architecture deliverables exist across backend, AI, frontend, and docs."""
    required_docs = [
        "README.md",
        "docs/ARCHITECTURE_CONTRACT.md",
        "docs/PROJECT_OVERVIEW.md",
        "docs/SYSTEM_ARCHITECTURE.md",
        "docs/DATABASE_SCHEMA.md",
        "docs/API_DOCUMENTATION.md",
        "docs/SECURITY_DOCUMENTATION.md",
        "docs/AI_MODEL_DOCUMENTATION.md",
        "docs/INSTALLATION_GUIDE.md",
        "docs/DEPLOYMENT_GUIDE.md",
        "docs/TESTING_GUIDE.md",
        "docs/CONTRIBUTING.md",
        "docs/CHANGELOG.md",
        "docs/DEVELOPMENT_PROGRESS.md",
    ]
    missing_docs = [d for d in required_docs if not (ROOT / d).exists()]

    ai_models_dir = ROOT / "ai_service" / "app" / "models"
    joblib_files = sorted(p.name for p in ai_models_dir.glob("*.joblib")) if ai_models_dir.exists() else []
    registry_exists = (ai_models_dir / "model_registry.json").exists()

    backend_apps_dir = ROOT / "backend" / "apps"
    django_apps = sorted(
        p.name for p in backend_apps_dir.iterdir() if p.is_dir() and (p / "models.py").exists()
    )
    frontend_dist_ready = (ROOT / "frontend" / "dist" / "index.html").exists()

    return {
        "missing_docs": missing_docs,
        "django_apps_count": len(django_apps),
        "django_apps": django_apps,
        "ai_joblib_artifacts": joblib_files,
        "ai_registry_present": registry_exists,
        "frontend_dist_built": frontend_dist_ready,
        "status": "READY" if (not missing_docs and len(django_apps) >= 22 and len(joblib_files) == 4 and registry_exists) else "INCOMPLETE",
    }


if __name__ == "__main__":
    summary = check_artifacts()
    print(json.dumps(summary, indent=2))
    sys.exit(0 if summary["status"] == "READY" else 1)

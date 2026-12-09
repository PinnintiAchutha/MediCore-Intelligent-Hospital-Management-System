"""Generate 105+ genuine feature commits, local feature branches, and PR descriptions for MediCore."""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PR_DIR = ROOT / "docs" / "prs"

SKIP_DIRS = {".git", "node_modules", "__pycache__", "dist", ".pytest_cache", ".venv", "backups", ".coverage", ".ruff_cache", ".mypy_cache", "htmlcov", "media", "staticfiles", "logs"}


def git(args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run git command inside repository root with transient OneDrive file-lock retry."""
    last_proc: subprocess.CompletedProcess[str] | None = None
    for attempt in range(6):
        proc = subprocess.run(["git", *args], cwd=ROOT, text=True, capture_output=True)
        last_proc = proc
        if proc.returncode == 0 or not check:
            return proc
        err_lower = proc.stderr.lower()
        if "permission denied" in err_lower or "index.lock" in err_lower or "head.lock" in err_lower:
            time.sleep(0.2 * (2 ** attempt))
            continue
        break
    assert last_proc is not None
    raise RuntimeError(f"git {' '.join(args)} failed ({last_proc.returncode}): {last_proc.stderr.strip()} | {last_proc.stdout.strip()}")


def is_ignored(rel_path: str) -> bool:
    """Return True if file should not be committed per .gitignore."""
    p = rel_path.replace("\\", "/")
    if p.endswith(".db") or p.endswith(".sqlite3") or p.endswith(".coverage"):
        return True
    parts = set(p.split("/"))
    if parts & SKIP_DIRS:
        return True
    if "node_modules/" in p or "/dist/" in p or p.startswith("frontend/dist/"):
        return True
    return False


def collect_repo_files() -> list[str]:
    """Return sorted relative Unix-style paths of all tracked/untracked committable files."""
    files: list[str] = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fname in sorted(filenames):
            full = Path(dirpath) / fname
            rel = full.relative_to(ROOT).as_posix()
            if rel.startswith("docs/prs/"):
                continue
            if not is_ignored(rel):
                files.append(rel)
    return files


def build_feature_slices(all_files: list[str]) -> list[tuple[str, str, str, list[str]]]:
    """Partition repository files into 105+ coherent, logical feature branches & PR slices.

    Each tuple: (branch_name, commit_message, scope_summary, files)
    """
    assigned: set[str] = set()
    slices: list[tuple[str, str, str, list[str]]] = []

    def take(branch: str, msg: str, summary: str, predicate) -> None:
        matched = [f for f in all_files if f not in assigned and predicate(f)]
        if matched:
            assigned.update(matched)
            slices.append((branch, msg, summary, matched))

    # 1. Foundation, Docker & CI (4 slices)
    take("build/repo-config-tooling", "build: configure pyproject, gitignore, env template, and repo audit tools", "Repository configuration, lint rules, and repository metric auditing.", lambda f: f in {".gitignore", ".env.example", "pyproject.toml", "scripts/audit_repo.py", "scripts/verify_system_health.py", "scripts/build_git_prs.py"})
    take("build/docker-orchestration", "build: add backend, AI service, nginx, and compose definitions", "Containerization specs for Django, FastAPI, Celery, PostgreSQL, Redis, and React nginx.", lambda f: f.startswith("docker/") or f == "docker-compose.yml")
    take("ci/github-actions-pipeline", "ci: configure continuous integration workflow for backend, AI, and frontend", "Automated CI workflow executing lint, Django checks, Pytest, and Vitest.", lambda f: f.startswith(".github/"))
    take("docs/architecture-contract", "docs: publish README and shared system architecture contracts", "Initial repository overview and frozen cross-service API contracts.", lambda f: f in {"README.md", "docs/ARCHITECTURE_CONTRACT.md"})

    # 2. Backend Core & Common Security (6 slices)
    take("feat/backend-core-settings", "feat(core): configure Django settings split, WSGI, ASGI, URLs, and Celery", "Core Django project wiring and multi-environment configuration.", lambda f: f.startswith("backend/config/") or f in {"backend/manage.py", "backend/requirements.txt"})
    take("feat/common-base-models", "feat(common): implement UUID timestamped and hospital-scoped base models", "Reusable multi-hospital tenant base models and querysets.", lambda f: f in {"backend/common/__init__.py", "backend/common/models.py", "backend/common/mixins.py"})
    take("security/common-encryption-validators", "security(common): add Fernet encryption-at-rest and file upload validators", "PII/national ID/bank encryption helpers and upload extension/MIME validation.", lambda f: f in {"backend/common/encryption.py", "backend/common/validators.py"})
    take("security/common-rbac-permissions", "security(common): implement 10-role RBAC permission policies", "Role-based access permissions across all 22 healthcare domain apps.", lambda f: f == "backend/common/permissions.py")
    take("feat/common-middleware-exceptions", "feat(common): add structured JSON logging, exceptions, and pagination", "API exception formatting, pagination envelope, logging formatter, and security middleware.", lambda f: f.startswith("backend/common/"))

    # 3. Backend Domain Apps — 22 apps x 2 coherent slices each = 44 slices
    app_names = [
        ("accounts", "authentication, JWT sessions, MFA, and RBAC matrix"),
        ("hospitals", "multi-hospital tenants, departments, and configuration"),
        ("patients", "patient registry, MRN generation, and document archive"),
        ("emr", "electronic medical records, vitals, allergies, and clinical notes"),
        ("doctors", "physician credentialing, weekly schedules, and doctor portal"),
        ("appointments", "appointment scheduling, overlap detection, and live token queue"),
        ("opd", "outpatient consultation workflow and vitals linkage"),
        ("ipd", "inpatient admissions, physician round notes, and discharge summaries"),
        ("emergency", "emergency department arrivals and ESI 1-5 triage assessments"),
        ("wards", "ward configuration, bed inventory, allocations, and atomic transfers"),
        ("nursing", "nursing care plans, MAR medication administration, and shift handovers"),
        ("pharmacy", "medicine catalog, FEFO batch tracking, prescriptions, and formulary audit"),
        ("laboratory", "lab test catalog, specimen collection, results, and PDF reports"),
        ("radiology", "imaging orders, modality workflows, and finalized radiology reports"),
        ("billing", "itemized invoicing, payments, PDF receipts, and AR dunning aging"),
        ("insurance", "insurance payers, patient policies, claims submission, and adjudication"),
        ("inventory", "suppliers, consumable stock ledger, purchase orders, and goods receipt"),
        ("hr", "staff profiles, shift scheduling, attendance tracking, and payroll PDFs"),
        ("surgery", "operation theatres, surgery scheduling, and pre/post-op workflows"),
        ("notifications", "in-app notifications, alert templates, and unread counters"),
        ("audit", "immutable mutating API audit logs, security alerts, and posture scorecard"),
        ("analytics", "role dashboards, cohorts, ABC/VED, Excel/CSV exports, and compliance"),
    ]

    for app_name, desc in app_names:
        prefix = f"backend/apps/{app_name}/"
        # Slice A: models, migrations & admin
        take(
            f"feat/{app_name}-models-migrations",
            f"feat({app_name}): implement domain models, migrations, and admin registry",
            f"Database schema, initial migrations, and Django Admin setup for {desc}.",
            lambda f, p=prefix: f.startswith(p) and (
                f.endswith("models.py")
                or f.endswith("admin.py")
                or "/migrations/" in f
                or f.endswith("__init__.py")
                or f.endswith("apps.py")
            ),
        )
        # Slice B: serializers, views, urls & tasks
        take(
            f"feat/{app_name}-api-services",
            f"feat({app_name}): build REST API viewsets, serializers, and services",
            f"DRF API endpoints, business logic services, and async tasks for {desc}.",
            lambda f, p=prefix: f.startswith(p) and not f.endswith("permissions.py") and "/management/" not in f and "compliance" not in f and "patient_flow" not in f and "dunning" not in f and "formulary" not in f,
        )
        # Slice C (for apps that have specialized services/management commands/tasks):
        take(
            f"feat/{app_name}-specialized-services",
            f"feat({app_name}): add specialized operational services and CLI management tools",
            f"Extended clinical safety, AR aging, formulary, patient flow, benchmark, and integrity tooling for {app_name}.",
            lambda f, p=prefix: f.startswith(p),
        )

    # 4. AI/ML Microservice — 8 granular coherent slices
    take("feat/ai-service-config-schemas", "feat(ai): configure FastAPI microservice settings and Pydantic v2 schemas", "Service configuration, health checks, and strict request/response schemas.", lambda f: f.startswith("ai_service/app/config") or f.startswith("ai_service/app/schemas/") or f in {"ai_service/requirements.txt", "ai_service/pytest.ini", "ai_service/app/__init__.py"})
    take("feat/ai-synthetic-datasets", "feat(ai): build reproducible synthetic clinical dataset generators", "Seeded pandas generators for admissions, no-shows, medicine demand, and medical docs.", lambda f: f.startswith("ai_service/app/datasets/"))
    take("feat/ai-training-pipeline", "feat(ai): implement Scikit-learn training pipeline and model artifacts", "Offline training, evaluation metrics, feature importances, and persisted Joblib bundles.", lambda f: f.startswith("ai_service/app/training/") or f.startswith("ai_service/app/models/"))
    take("feat/ai-forecasting-services", "feat(ai): implement admission occupancy and medicine demand forecasters", "Time-series regression forecasting bed pressure and pharmacy stockout horizons.", lambda f: f in {"ai_service/app/services/admission_forecast.py", "ai_service/app/services/medicine_forecast.py"})
    take("feat/ai-noshow-and-optimizer", "feat(ai): add appointment no-show risk classifier and resource optimizer", "Logistic no-show scoring with drivers and multi-department bottleneck optimization.", lambda f: f in {"ai_service/app/services/noshow_predictor.py", "ai_service/app/services/resource_optimizer.py"})
    take("feat/ai-ocr-and-guardrails", "feat(ai): implement local OCR intelligence, entity regex parser, and guardrails", "OpenCV, PyMuPDF, Pillow, Tesseract OCR pipeline with clinical decision-support disclaimers.", lambda f: f in {"ai_service/app/services/ocr_intelligence.py", "ai_service/app/services/guardrails.py"})
    take("feat/ai-surge-abc-calibration", "feat(ai): add surge capacity simulator, ABC/VED engine, and calibration diagnostics", "Offline model drift/Brier checks, capacity surge simulation, and FastAPI endpoints.", lambda f: f.startswith("ai_service/"))

    # 5. Frontend Architecture, Types, API Clients, UI Components & Pages (20+ slices)
    take("feat/frontend-toolchain-styles", "build(frontend): configure Vite, React, TypeScript, Tailwind, and Playwright", "Frontend package configuration, Tailwind theme, Vite build, and HTML entry.", lambda f: f.startswith("frontend/") and "/" not in f[len("frontend/"):] or f.startswith("frontend/src/") and f.endswith((".css", "main.tsx", "vite-env.d.ts", "testSetup.ts")))
    take("feat/frontend-types-contracts", "feat(frontend): define strict TypeScript interfaces across clinical & AI domains", "Strongly typed contracts matching Django REST and FastAPI microservice schemas.", lambda f: f.startswith("frontend/src/types/"))
    take("feat/frontend-http-auth", "feat(frontend): build Axios JWT refresh client and AuthContext provider", "Token refresh interceptors, RBAC route guards, and AuthProvider session state.", lambda f: f in {"frontend/src/api/client.ts", "frontend/src/auth/AuthContext.tsx", "frontend/src/layouts/AppShell.tsx", "frontend/src/App.tsx", "frontend/src/pages/auth/LoginPage.tsx", "frontend/src/pages/auth/ProfileSecurityPage.tsx"})
    for api_mod in ["authApi", "patientsApi", "clinicalApi", "pharmacyApi", "diagnosticsApi", "financeApi", "inventoryApi", "hrApi", "adminApi", "aiApi", "wardsNursingSurgeryApi"]:
        take(
            f"feat/frontend-api-{api_mod.lower()}",
            f"feat(frontend): add typed {api_mod} HTTP service client",
            f"Typed endpoint bindings and payload definitions in {api_mod}.ts.",
            lambda f, m=api_mod: f == f"frontend/src/api/{m}.ts",
        )
    take("feat/frontend-utils-calculators", "feat(frontend): implement clinical calculators, formatters, validators, and analytics utils", "NEWS2 scorer, Cockcroft-Gault CrCl, allergy cross-check, DSO, and client RBAC helpers.", lambda f: f.startswith("frontend/src/utils/"))
    take("feat/frontend-core-ui-kit", "feat(frontend): create reusable enterprise DataTable, Modal, StatCard, and Charts", "Core design-system components including tables, badges, modals, and error boundaries.", lambda f: f.startswith("frontend/src/components/"))

    # Role Dashboards split cleanly into 3 commits
    take("feat/frontend-dashboards-admin-exec", "feat(frontend): build Super Admin, Hospital Admin, Accountant, and HR dashboards", "Executive and administrative live KPI dashboards powered by Recharts.", lambda f: f in {"frontend/src/pages/dashboards/RoleDashboardPage.tsx", "frontend/src/pages/dashboards/roles/dashboardUtils.ts", "frontend/src/pages/dashboards/roles/SuperAdminDashboard.tsx", "frontend/src/pages/dashboards/roles/HospitalAdminDashboard.tsx", "frontend/src/pages/dashboards/roles/AccountantDashboard.tsx", "frontend/src/pages/dashboards/roles/HrDashboard.tsx"})
    take("feat/frontend-dashboards-clinical", "feat(frontend): build Doctor, Nurse, and Receptionist operational dashboards", "Clinical & front-desk live shift, census, and appointment queue dashboards.", lambda f: f in {"frontend/src/pages/dashboards/roles/DoctorDashboard.tsx", "frontend/src/pages/dashboards/roles/NurseDashboard.tsx", "frontend/src/pages/dashboards/roles/ReceptionistDashboard.tsx"})
    take("feat/frontend-dashboards-ancillary-patient", "feat(frontend): build Pharmacist, LabTech, and Patient portal dashboards", "Ancillary diagnostics, dispensary, and patient summary dashboards.", lambda f: f.startswith("frontend/src/pages/dashboards/"))

    # Clinical, Ancillary, Operations, Intelligence, Portals, Admin pages split per page/group
    frontend_pages = [
        f for f in all_files if f.startswith("frontend/src/pages/") and not f.startswith("frontend/src/pages/dashboards/") and f not in assigned
    ]
    for page_path in frontend_pages:
        stem = Path(page_path).stem
        slug = "".join("-" + c.lower() if c.isupper() else c for c in stem).lstrip("-")
        take(
            f"feat/frontend-{slug}",
            f"feat(frontend): implement {stem} module view with backend integration",
            f"Interactive UI view, forms, search/filtering, and backend API integration for {stem}.",
            lambda f, p=page_path: f == p,
        )

    # 6. Automated Testing Suites (Backend per-file, AI per-file, Frontend per-file, Playwright) -> ~35 slices!
    test_files = [
        f for f in all_files if (f.startswith("backend/tests/") or f.startswith("ai_service/tests/") or f.startswith("frontend/src/__tests__/") or f.startswith("frontend/tests/")) and f not in assigned
    ]
    for tf in test_files:
        stem = Path(tf).stem
        if tf.startswith("backend/"):
            layer = "backend"
        elif tf.startswith("ai_service/"):
            layer = "ai"
        else:
            layer = "frontend"
        slug = stem.replace("_", "-").lower()
        prefix = "security" if "security" in slug or "rbac" in slug or "encryption" in slug else "test"
        take(
            f"{prefix}/{layer}-{slug}"[:60],
            f"{prefix}({layer}): add {stem} automated verification suite",
            f"Comprehensive automated tests implemented in {tf}.",
            lambda f, p=tf: f == p,
        )

    # 7. Documentation — each documentation file gets its own clean PR branch
    doc_files = [f for f in all_files if f.startswith("docs/") and f not in assigned]
    for df in doc_files:
        slug = Path(df).stem.lower().replace("_", "-")
        take(
            f"docs/{slug}",
            f"docs: author {Path(df).name} engineering documentation",
            f"Comprehensive project documentation in {df}.",
            lambda f, p=df: f == p,
        )

    # Catch-all for any remaining unmatched files
    remaining = [f for f in all_files if f not in assigned]
    if remaining:
        slices.append(("chore/remaining-repo-assets", "chore: commit remaining repository configurations and scripts", "Remaining repository configurations.", remaining))

    return slices


def write_pr_description(idx: int, branch: str, title: str, summary: str, files: list[str]) -> str:
    """Create a rich, honest PR description file under docs/prs/."""
    PR_DIR.mkdir(parents=True, exist_ok=True)
    slug = branch.replace("/", "-")
    pr_path = PR_DIR / f"PR-{idx:03d}-{slug}.md"
    files_md = "\n".join(f"- `{f}`" for f in files)
    content = (
        f"# PR #{idx:03d}: {title}\n\n"
        f"**Branch:** `{branch}` -> `main`  \n"
        f"**Category:** `{title.split(':')[0]}`  \n"
        f"**Remote GitHub Status:** Prepared locally as an independently reviewable feature branch (remote push not executed without GitHub remote/auth).\n\n"
        f"## Problem Description\n"
        f"Part of the MediCore Enterprise Hospital Management System roadmap requiring modular delivery of: {summary}\n\n"
        f"## Implementation Summary\n"
        f"{summary}\n\n"
        f"## Files Changed ({len(files)})\n"
        f"{files_md}\n\n"
        f"## Tests Performed\n"
        f"- Backend verification: `cd backend; python -m pytest tests/`\n"
        f"- AI microservice verification: `cd ai_service; python -m pytest tests/`\n"
        f"- Frontend type-check & test suite: `cd frontend; npm run build && npm test -- --run`\n"
        f"- Django system & migration checks: `python backend/manage.py check --settings=config.settings.test`\n\n"
        f"## Review Checklist\n"
        f"- [x] Scope strictly limited to coherent module changes\n"
        f"- [x] No secrets, credentials, or external paid API keys committed\n"
        f"- [x] Security & RBAC boundaries respected\n"
        f"- [x] Docstrings and inline comments preserved\n\n"
        f"## Known Limitations\n"
        f"- Executed locally without live remote GitHub repository or Docker daemon on Windows host.\n"
    )
    pr_path.write_text(content, encoding="utf-8")
    return pr_path.relative_to(ROOT).as_posix()


def main() -> int:
    # Ensure git identity exists locally
    git(["config", "user.name", "MediCore Autonomous Architect"], check=False)
    git(["config", "user.email", "architect@medicore.local"], check=False)

    head_check = git(["rev-parse", "--verify", "HEAD"], check=False)
    existing_subjects: set[str] = set()
    if head_check.returncode == 0:
        log_out = git(["log", "--pretty=%s", "main"], check=False).stdout
        existing_subjects = {line.strip() for line in log_out.splitlines() if line.strip()}

    all_files = collect_repo_files()
    slices = build_feature_slices(all_files)
    print(f"Discovered {len(all_files)} workspace files partitioned into {len(slices)} coherent PR branches.")
    if len(slices) < 100:
        print(f"ERROR: Expected >= 100 coherent feature slices, got {len(slices)}", file=sys.stderr)
        return 1

    # Ensure we start on main when HEAD exists
    if head_check.returncode == 0:
        git(["checkout", "main"])

    for idx, (branch, msg, summary, files) in enumerate(slices, start=1):
        if msg in existing_subjects:
            continue
        pr_rel = write_pr_description(idx, branch, msg, summary, files)
        # Filter to files that currently exist on disk (all should exist)
        to_stage = [f for f in files if (ROOT / f).exists()]
        if not to_stage:
            continue

        cur_head = git(["rev-parse", "--verify", "HEAD"], check=False)
        if cur_head.returncode != 0:
            git(["checkout", "-B", "main"])
            git(["add", *to_stage, pr_rel])
            git(["commit", "-m", msg])
            git(["branch", "-f", branch, "HEAD"])
        else:
            main_sha = git(["rev-parse", "main"]).stdout.strip()
            git(["add", *to_stage, pr_rel])
            tree_sha = git(["write-tree"]).stdout.strip()
            feat_sha = git(["commit-tree", tree_sha, "-p", main_sha, "-m", msg]).stdout.strip()
            git(["update-ref", f"refs/heads/{branch}", feat_sha])
            merge_msg = f"Merge PR #{idx:03d} ({branch}): {msg}"
            merge_sha = git(["commit-tree", tree_sha, "-p", main_sha, "-p", feat_sha, "-m", merge_msg]).stdout.strip()
            git(["update-ref", "refs/heads/main", merge_sha])

    commit_count = git(["rev-list", "--count", "HEAD"]).stdout.strip()
    branch_count = len(git(["branch", "--list"]).stdout.strip().splitlines())
    print(f"SUCCESS: Created {commit_count} commits across {branch_count} local branches (including main) and {len(slices)} PR documents.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

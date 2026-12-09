"""Tests for Notifications, Role-Aware Analytics Dashboards, CSV Export, Seed, Backup, and Performance."""
from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from apps.accounts.models import UserRole
from apps.notifications.models import Notification
from django.core.management import call_command

pytestmark = pytest.mark.django_db


def test_notifications_unread_mark_read_and_mark_all_read(auth_client_for, hospital, doctor_user):
    client = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    n1 = Notification.objects.create(hospital=hospital, recipient=doctor_user, title="Lab Ready", message="CBC verified", category="LAB")
    Notification.objects.create(hospital=hospital, recipient=doctor_user, title="ER Alert", message="ESI-1 arrival", category="EMERGENCY", priority="HIGH")

    cnt = client.get("/api/v1/notifications/unread_count/")
    assert cnt.status_code == 200
    assert cnt.data["unread_count"] == 2

    mr = client.post(f"/api/v1/notifications/{n1.id}/mark_read/")
    assert mr.status_code == 200
    assert mr.data["is_read"] is True

    mar = client.post("/api/v1/notifications/mark_all_read/")
    assert mar.status_code == 200
    assert client.get("/api/v1/notifications/unread_count/").data["unread_count"] == 0


@pytest.mark.parametrize(
    "role",
    [
        UserRole.SUPER_ADMIN,
        UserRole.HOSPITAL_ADMIN,
        UserRole.DOCTOR,
        UserRole.NURSE,
        UserRole.RECEPTIONIST,
        UserRole.PHARMACIST,
        UserRole.LAB_TECH,
        UserRole.ACCOUNTANT,
        UserRole.HR_MANAGER,
        UserRole.PATIENT,
    ],
)
def test_analytics_dashboard_returns_role_specific_payload(auth_client_for, hospital, role):
    client = auth_client_for(role, hospital)
    resp = client.get("/api/v1/analytics/dashboard/")
    assert resp.status_code == 200
    assert resp.data["role"] == role
    assert isinstance(resp.data["kpi_cards"], list)
    assert len(resp.data["kpi_cards"]) >= 4
    assert "admissions_trend" in resp.data
    assert "department_workload" in resp.data
    assert "bed_occupancy_by_ward" in resp.data


def test_csv_export_endpoints_and_rbac(auth_client_for, hospital):
    admin_client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    for rtype in ("clinical", "financial", "inventory"):
        res = admin_client.get("/api/v1/analytics/export-csv/", {"report_type": rtype})
        assert res.status_code == 200
        assert "text/csv" in res["Content-Type"]

    # Nurse cannot export financial CSV
    nurse_client = auth_client_for(UserRole.NURSE, hospital)
    denied = nurse_client.get("/api/v1/analytics/export-csv/", {"report_type": "financial"})
    assert denied.status_code == 403


def test_ai_proxy_rejects_disallowed_target_endpoint(auth_client_for, hospital):
    client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    bad = client.post(
        "/api/v1/analytics/ai-proxy/",
        {"endpoint": "http://evil.example.com/steal", "payload": {}},
        format="json",
    )
    assert bad.status_code == 400


def test_seed_synthetic_data_idempotency_and_backup_command(tmp_path: Path, settings):
    import sqlite3

    call_command("seed_synthetic_data")
    call_command("seed_synthetic_data")

    db_file = tmp_path / "test_backup_src.sqlite3"
    conn = sqlite3.connect(str(db_file))
    conn.execute("CREATE TABLE IF NOT EXISTS ping (id INTEGER PRIMARY KEY);")
    conn.commit()
    conn.close()

    settings.DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": str(db_file),
        }
    }
    backup_dir = tmp_path / "backups"
    call_command("backup_db", output_dir=str(backup_dir))
    manifest_path = backup_dir / "backup_manifest.json"
    assert manifest_path.exists()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert len(manifest) >= 1
    assert "sha256" in manifest[0]


def test_dashboard_and_patient_list_performance_under_threshold(auth_client_for, hospital):
    call_command("seed_synthetic_data")
    client = auth_client_for(UserRole.SUPER_ADMIN, hospital)

    t0 = time.perf_counter()
    dash = client.get("/api/v1/analytics/dashboard/")
    dash_ms = (time.perf_counter() - t0) * 1000
    assert dash.status_code == 200
    assert dash_ms < 2500

    t1 = time.perf_counter()
    pts = client.get("/api/v1/patients/patients/")
    pts_ms = (time.perf_counter() - t1) * 1000
    assert pts.status_code == 200
    assert pts_ms < 1500

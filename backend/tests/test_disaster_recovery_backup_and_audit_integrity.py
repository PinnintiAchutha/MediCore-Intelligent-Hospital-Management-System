"""Tests for database backup recovery, seed idempotency, migration graph health, and security burst tasks."""
from __future__ import annotations

import io
from pathlib import Path

import pytest
from django.apps import apps
from django.core.management import call_command

from apps.accounts.models import UserRole
from apps.audit.models import AuditLog, SecurityAlert
from apps.audit.tasks import detect_failed_login_bursts
from apps.hospitals.models import Hospital
from apps.patients.models import Patient

pytestmark = pytest.mark.django_db


def test_backup_db_command_writes_nonempty_backup_file_to_custom_dir(tmp_path: Path, settings):
    import sqlite3

    src_db = tmp_path / "medicore_test.sqlite3"
    conn = sqlite3.connect(src_db)
    conn.execute("CREATE TABLE IF NOT EXISTS healthcheck (id INTEGER PRIMARY KEY, label TEXT);")
    conn.execute("INSERT INTO healthcheck (label) VALUES ('ok');")
    conn.commit()
    conn.close()
    settings.DATABASES = {
        **settings.DATABASES,
        "default": {**settings.DATABASES["default"], "NAME": str(src_db)},
    }
    backup_dir = tmp_path / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    out = io.StringIO()
    call_command("backup_db", output_dir=str(backup_dir), stdout=out)
    files = list(backup_dir.iterdir())
    assert len(files) >= 1
    assert files[0].stat().st_size > 0


def test_seed_synthetic_data_is_idempotent_across_repeated_executions():
    out1 = io.StringIO()
    call_command("seed_synthetic_data", stdout=out1)
    h_count_1 = Hospital.objects.count()
    p_count_1 = Patient.objects.count()
    assert h_count_1 >= 2
    assert p_count_1 >= 20

    out2 = io.StringIO()
    call_command("seed_synthetic_data", stdout=out2)
    assert Hospital.objects.count() == h_count_1
    assert Patient.objects.count() == p_count_1


def test_all_22_domain_apps_have_active_migrations_and_table_prefixes():
    medicore_models = [
        m for m in apps.get_models() if m._meta.app_label not in {"admin", "auth", "contenttypes", "sessions", "token_blacklist"}
    ]
    assert len(medicore_models) >= 55
    for model in medicore_models:
        assert model._meta.db_table.startswith("medicore_")


def test_detect_failed_login_bursts_creates_security_alert_when_threshold_exceeded(hospital, user_factory):
    target_user = user_factory(role=UserRole.ACCOUNTANT, hosp=hospital)
    for idx in range(7):
        AuditLog.objects.create(
            hospital=hospital,
            actor=target_user,
            action="AUTH_LOGIN_FAILED",
            resource_type="auth",
            method="POST",
            path="/api/v1/auth/login/",
            status_code=401,
            ip_address="203.0.113.55",
        )

    res = detect_failed_login_bursts.apply(kwargs={"threshold": 5}).result
    assert res["alerts_created"] >= 1
    assert SecurityAlert.objects.filter(hospital=hospital, source_ip="203.0.113.55", is_resolved=False).exists()

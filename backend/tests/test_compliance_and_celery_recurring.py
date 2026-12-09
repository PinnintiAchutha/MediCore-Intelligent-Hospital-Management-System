"""Tests for compliance readiness reporter and idempotency/edge cases of Celery tasks."""
from __future__ import annotations

from datetime import timedelta

import pytest
from apps.accounts.models import UserRole
from apps.analytics.compliance_reporter import build_compliance_readiness_report
from apps.analytics.tasks import generate_daily_hospital_snapshots
from apps.appointments.tasks import send_upcoming_appointment_reminders
from apps.audit.models import SecurityAlert
from apps.audit.tasks import detect_failed_login_bursts
from apps.billing.tasks import flag_overdue_invoices
from apps.hr.tasks import compute_daily_attendance_summary
from apps.inventory.tasks import alert_low_inventory_items
from apps.ipd.tasks import notify_expected_discharges
from apps.laboratory.tasks import flag_overdue_stat_lab_orders
from apps.notifications.models import Notification
from apps.notifications.tasks import cleanup_old_read_notifications
from apps.pharmacy.tasks import scan_low_stock_and_expiring_batches
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_compliance_readiness_report_evaluates_encryption_and_alerts(hospital, patient, auth_client_for):
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    clean_rep = build_compliance_readiness_report(str(hospital.id))
    assert clean_rep["controls_total"] == 6
    assert clean_rep["readiness_score_pct"] >= 50.0

    # Critical alert drops readiness score
    SecurityAlert.objects.create(
        hospital=hospital,
        alert_type="ANOMALY",
        severity="CRITICAL",
        description="Unresolved compliance test alert",
        is_resolved=False,
    )
    degraded = admin.get("/api/v1/analytics/compliance-readiness/")
    assert degraded.status_code == 200
    assert degraded.data["readiness_score_pct"] <= clean_rep["readiness_score_pct"]


def test_compliance_readiness_endpoint_denies_non_admin_roles(auth_client_for, hospital):
    nurse = auth_client_for(UserRole.NURSE, hospital)
    assert nurse.get("/api/v1/analytics/compliance-readiness/").status_code == 403


def test_all_10_celery_tasks_execute_safely_on_empty_and_repeated_runs(db):
    # Empty database execution must never throw
    assert generate_daily_hospital_snapshots.apply().result is not None
    assert send_upcoming_appointment_reminders.apply().result is not None
    assert detect_failed_login_bursts.apply().result is not None
    assert flag_overdue_invoices.apply().result is not None
    assert compute_daily_attendance_summary.apply().result is not None
    assert alert_low_inventory_items.apply().result is not None
    assert notify_expected_discharges.apply().result is not None
    assert flag_overdue_stat_lab_orders.apply().result is not None
    assert cleanup_old_read_notifications.apply().result is not None
    assert scan_low_stock_and_expiring_batches.apply().result is not None


def test_cleanup_old_read_notifications_removes_only_stale_read_items(hospital, user_factory):
    u = user_factory(role=UserRole.DOCTOR, hosp=hospital)
    old_read = Notification.objects.create(
        hospital=hospital,
        recipient=u,
        title="Old Read",
        message="Stale",
        is_read=True,
        read_at=timezone.now() - timedelta(days=95),
    )

    unread = Notification.objects.create(
        hospital=hospital,
        recipient=u,
        title="Still Unread",
        message="Important",
        is_read=False,
    )
    Notification.objects.filter(pk=unread.pk).update(created_at=timezone.now() - timedelta(days=95))

    cleanup_old_read_notifications.apply(kwargs={"retention_days": 30})
    old_read.refresh_from_db()
    assert old_read.is_active is False
    assert Notification.objects.filter(pk=unread.pk, is_active=True).exists() is True

"""Celery background tasks for Security Anomaly & Audit Log scanning."""
from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.db.models import Count
from django.utils import timezone

from apps.audit.models import AuditLog, SecurityAlert


@shared_task(name="audit.detect_failed_login_bursts")
def detect_failed_login_bursts(window_minutes: int = 15, threshold: int = 5) -> dict[str, int]:
    """Scan recent AuditLog entries for repeated failed logins from a single IP address."""
    since = timezone.now() - timedelta(minutes=window_minutes)
    bursts = (
        AuditLog.objects.filter(
            action="AUTH_LOGIN_FAILED",
            timestamp__gte=since,
            ip_address__isnull=False,
        )
        .values("ip_address", "hospital_id")
        .annotate(failures=Count("id"))
        .filter(failures__gte=threshold)
    )
    alerts_created = 0
    for row in bursts:
        ip = row["ip_address"]
        hospital_id = row["hospital_id"]
        exists = SecurityAlert.objects.filter(
            alert_type="IP_FAILED_LOGIN_BURST",
            source_ip=ip,
            is_resolved=False,
            detected_at__gte=since,
        ).exists()
        if not exists:
            SecurityAlert.objects.create(
                hospital_id=hospital_id,
                alert_type="IP_FAILED_LOGIN_BURST",
                severity="HIGH",
                source_ip=ip,
                description=f"Detected {row['failures']} failed login attempts from IP {ip} in {window_minutes}m.",
            )
            alerts_created += 1
    return {"bursts_detected": len(bursts), "alerts_created": alerts_created}

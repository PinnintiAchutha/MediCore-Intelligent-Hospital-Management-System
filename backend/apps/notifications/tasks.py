"""Celery background tasks for Notification maintenance and template dispatch."""
from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.notifications.models import Notification


@shared_task(name="notifications.cleanup_old_read_notifications")
def cleanup_old_read_notifications(retention_days: int = 90) -> dict[str, int]:
    """Soft-deactivate read notifications older than retention_days."""
    cutoff = timezone.now() - timedelta(days=retention_days)
    updated = Notification.objects.filter(
        is_active=True,
        is_read=True,
        read_at__lt=cutoff,
    ).update(is_active=False)
    return {"archived_notifications": updated}

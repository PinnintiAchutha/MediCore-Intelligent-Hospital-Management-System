"""Celery background tasks for HR attendance rollups."""
from __future__ import annotations

from celery import shared_task
from django.db.models import Count, Sum
from django.utils import timezone

from apps.hr.models import AttendanceRecord


@shared_task(name="hr.compute_daily_attendance_summary")
def compute_daily_attendance_summary() -> dict[str, object]:
    """Aggregate daily attendance counts and total hours worked across hospitals."""
    today = timezone.localdate()
    qs = AttendanceRecord.objects.filter(is_active=True, date=today)
    by_status = dict(qs.values_list("status").annotate(total=Count("id")))
    total_hours = float(qs.aggregate(total=Sum("hours_worked"))["total"] or 0.0)
    return {
        "date": today.isoformat(),
        "total_records": qs.count(),
        "total_hours": round(total_hours, 2),
        "by_status": by_status,
    }

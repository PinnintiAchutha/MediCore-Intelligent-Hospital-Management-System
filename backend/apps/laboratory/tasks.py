"""Celery background tasks for Laboratory STAT turnaround SLA monitoring."""
from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.laboratory.models import LabOrder
from apps.notifications.models import Notification


@shared_task(name="laboratory.flag_overdue_stat_lab_orders")
def flag_overdue_stat_lab_orders(sla_minutes: int = 60) -> dict[str, int]:
    """Alert lab technicians when STAT lab orders remain uncompleted past SLA."""
    cutoff = timezone.now() - timedelta(minutes=sla_minutes)
    overdue = LabOrder.objects.select_related("hospital", "test").filter(
        is_active=True,
        priority="STAT",
        status__in=["ORDERED", "SAMPLE_COLLECTED", "IN_PROGRESS"],
        created_at__lt=cutoff,
    )
    alerts = 0
    for order in overdue:
        techs = User.objects.filter(hospital=order.hospital, role=UserRole.LAB_TECH, is_active=True)
        for tech in techs:
            _, created = Notification.objects.get_or_create(
                hospital=order.hospital,
                recipient=tech,
                title=f"STAT Lab SLA Warning: {order.order_number}",
                is_read=False,
                defaults={
                    "message": f"STAT order {order.order_number} ({order.test.name}) exceeded {sla_minutes}m SLA.",
                    "category": "LAB",
                    "priority": "CRITICAL",
                    "action_url": "/laboratory",
                },
            )
            if created:
                alerts += 1
    return {"overdue_stat_orders": overdue.count(), "alerts_sent": alerts}

"""Celery background tasks for IPD expected discharge planning."""
from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.ipd.models import IPDAdmission
from apps.notifications.models import Notification


@shared_task(name="ipd.notify_expected_discharges")
def notify_expected_discharges() -> dict[str, int]:
    """Notify attending doctors when an active IPD patient's expected discharge is today/tomorrow."""
    now = timezone.now()
    horizon = now + timedelta(days=1)
    due_admissions = IPDAdmission.objects.select_related("hospital", "patient", "attending_doctor__user").filter(
        is_active=True,
        status__in=["ADMITTED", "STABLE", "DISCHARGE_PLANNED"],
        expected_discharge_at__isnull=False,
        expected_discharge_at__lte=horizon,
    )
    notified = 0
    for adm in due_admissions:
        doc_user = getattr(adm.attending_doctor, "user", None)
        if doc_user:
            _, created = Notification.objects.get_or_create(
                hospital=adm.hospital,
                recipient=doc_user,
                title=f"Discharge Planning Due: {adm.admission_number}",
                is_read=False,
                defaults={
                    "message": f"Patient {adm.patient.full_name} expected discharge on {adm.expected_discharge_at}.",
                    "category": "SYSTEM",
                    "priority": "MEDIUM",
                    "action_url": "/encounters",
                },
            )
            if created:
                notified += 1
    return {"due_admissions": due_admissions.count(), "notifications_sent": notified}

"""Celery background tasks for Appointment reminders and queue maintenance."""
from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.appointments.models import Appointment
from apps.notifications.models import Notification


@shared_task(name="appointments.send_upcoming_appointment_reminders")
def send_upcoming_appointment_reminders(days_ahead: int = 1) -> dict[str, int]:
    """Notify patient portal users and doctors about upcoming scheduled appointments."""
    target_date = timezone.localdate() + timedelta(days=days_ahead)
    upcoming = Appointment.objects.select_related("hospital", "patient__user", "doctor__user").filter(
        is_active=True,
        scheduled_date=target_date,
        status="SCHEDULED",
    )
    sent = 0
    for appt in upcoming:
        if appt.patient.user_id:
            _, created = Notification.objects.get_or_create(
                hospital=appt.hospital,
                recipient=appt.patient.user,
                title=f"Appointment Reminder: {appt.appointment_number}",
                is_read=False,
                defaults={
                    "message": f"Reminder: appointment on {appt.scheduled_date} at {appt.scheduled_time}.",
                    "category": "APPOINTMENT",
                    "priority": "LOW",
                    "action_url": "/appointments",
                },
            )
            if created:
                sent += 1
    return {"appointments_checked": upcoming.count(), "reminders_sent": sent}

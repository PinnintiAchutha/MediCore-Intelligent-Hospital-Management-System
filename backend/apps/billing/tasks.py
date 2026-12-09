"""Celery background tasks for Billing overdue invoice detection and reminders."""
from __future__ import annotations

from celery import shared_task
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.billing.models import Invoice
from apps.notifications.models import Notification


@shared_task(name="billing.flag_overdue_invoices")
def flag_overdue_invoices() -> dict[str, int]:
    """Transition past-due ISSUED/PARTIALLY_PAID invoices to OVERDUE and notify accountants."""
    today = timezone.localdate()
    overdue_qs = Invoice.objects.select_related("hospital", "patient").filter(
        is_active=True,
        status__in=["ISSUED", "PARTIALLY_PAID"],
        due_date__lt=today,
    )
    updated_count = 0
    notifications_sent = 0

    for invoice in overdue_qs:
        invoice.status = "OVERDUE"
        invoice.save(update_fields=["status", "updated_at"])
        updated_count += 1

        recipients = User.objects.filter(
            hospital=invoice.hospital,
            is_active=True,
            role__in=[UserRole.ACCOUNTANT, UserRole.HOSPITAL_ADMIN],
        )
        for user in recipients:
            _, created = Notification.objects.get_or_create(
                hospital=invoice.hospital,
                recipient=user,
                title=f"Overdue Invoice: {invoice.invoice_number}",
                is_read=False,
                defaults={
                    "message": f"Invoice {invoice.invoice_number} for {invoice.patient.full_name} is past due ({invoice.due_date}).",
                    "category": "BILLING",
                    "priority": "MEDIUM",
                    "action_url": "/billing",
                },
            )
            if created:
                notifications_sent += 1

    return {"overdue_marked": updated_count, "notifications_sent": notifications_sent}

"""Celery background tasks for Pharmacy stock and batch expiry monitoring."""
from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.db.models import F
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.notifications.models import Notification
from apps.pharmacy.models import Medicine, MedicineBatch


@shared_task(name="pharmacy.scan_low_stock_and_expiring_batches")
def scan_low_stock_and_expiring_batches(expiry_days: int = 30) -> dict[str, int]:
    """Scan all active hospitals for low-stock medicines and soon-to-expire batches."""
    today = timezone.localdate()
    cutoff = today + timedelta(days=expiry_days)
    low_stock_alerts = 0
    expiry_alerts = 0

    low_meds = Medicine.objects.select_related("hospital").filter(
        is_active=True, current_stock__lte=F("reorder_level")
    )
    for med in low_meds:
        recipients = User.objects.filter(
            hospital=med.hospital,
            is_active=True,
            role__in=[UserRole.PHARMACIST, UserRole.HOSPITAL_ADMIN],
        )
        for user in recipients:
            _, created = Notification.objects.get_or_create(
                hospital=med.hospital,
                recipient=user,
                title=f"Low Stock Alert: {med.name}",
                is_read=False,
                defaults={
                    "message": f"{med.name} ({med.sku}) stock is {med.current_stock} (reorder level {med.reorder_level}).",
                    "category": "PHARMACY",
                    "priority": "HIGH",
                    "action_url": "/pharmacy",
                },
            )
            if created:
                low_stock_alerts += 1

    expiring_batches = MedicineBatch.objects.select_related("hospital", "medicine").filter(
        is_active=True,
        quantity_remaining__gt=0,
        expiry_date__gte=today,
        expiry_date__lte=cutoff,
    )
    for batch in expiring_batches:
        recipients = User.objects.filter(
            hospital=batch.hospital,
            is_active=True,
            role__in=[UserRole.PHARMACIST, UserRole.HOSPITAL_ADMIN],
        )
        for user in recipients:
            _, created = Notification.objects.get_or_create(
                hospital=batch.hospital,
                recipient=user,
                title=f"Expiring Batch Alert: {batch.medicine.name} ({batch.batch_number})",
                is_read=False,
                defaults={
                    "message": f"Batch {batch.batch_number} expires on {batch.expiry_date} ({batch.quantity_remaining} units left).",
                    "category": "PHARMACY",
                    "priority": "MEDIUM",
                    "action_url": "/pharmacy",
                },
            )
            if created:
                expiry_alerts += 1

    return {"low_stock_alerts": low_stock_alerts, "expiry_alerts": expiry_alerts}

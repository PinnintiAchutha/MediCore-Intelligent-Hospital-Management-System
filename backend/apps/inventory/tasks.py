"""Celery background tasks for Inventory reorder alerts."""
from __future__ import annotations

from celery import shared_task
from django.db.models import F

from apps.accounts.models import User, UserRole
from apps.inventory.models import InventoryItem
from apps.notifications.models import Notification


@shared_task(name="inventory.alert_low_inventory_items")
def alert_low_inventory_items() -> dict[str, int]:
    """Alert hospital admins and finance/procurement staff when inventory falls below reorder level."""
    low_items = InventoryItem.objects.select_related("hospital").filter(
        is_active=True, current_stock__lte=F("reorder_level")
    )
    alerts = 0
    for item in low_items:
        recipients = User.objects.filter(
            hospital=item.hospital,
            is_active=True,
            role__in=[UserRole.HOSPITAL_ADMIN, UserRole.ACCOUNTANT],
        )
        for user in recipients:
            _, created = Notification.objects.get_or_create(
                hospital=item.hospital,
                recipient=user,
                title=f"Inventory Reorder Alert: {item.sku}",
                is_read=False,
                defaults={
                    "message": f"{item.name} stock is {item.current_stock} {item.unit} (reorder level {item.reorder_level}).",
                    "category": "SYSTEM",
                    "priority": "MEDIUM",
                    "action_url": "/inventory",
                },
            )
            if created:
                alerts += 1
    return {"low_items": low_items.count(), "alerts_created": alerts}

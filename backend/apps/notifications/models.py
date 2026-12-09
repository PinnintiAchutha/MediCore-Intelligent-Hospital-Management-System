"""Notification and NotificationTemplate models."""
from __future__ import annotations

from common.models import HospitalScopedModel
from django.conf import settings
from django.db import models


class NotificationCategory(models.TextChoices):
    APPOINTMENT = "APPOINTMENT", "Appointment"
    LAB = "LAB", "Laboratory"
    PHARMACY = "PHARMACY", "Pharmacy"
    BILLING = "BILLING", "Billing"
    EMERGENCY = "EMERGENCY", "Emergency"
    HR = "HR", "Human Resources"
    SECURITY = "SECURITY", "Security"
    SYSTEM = "SYSTEM", "System"


class NotificationPriority(models.TextChoices):
    LOW = "LOW", "Low"
    MEDIUM = "MEDIUM", "Medium"
    HIGH = "HIGH", "High"
    CRITICAL = "CRITICAL", "Critical"


class NotificationChannel(models.TextChoices):
    IN_APP = "IN_APP", "In-App"
    EMAIL = "EMAIL", "Email"
    SMS = "SMS", "SMS"


class Notification(HospitalScopedModel):
    """User-targeted multi-category alert or workflow notification."""

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        db_index=True,
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    category = models.CharField(
        max_length=24,
        choices=NotificationCategory.choices,
        default=NotificationCategory.SYSTEM,
        db_index=True,
    )
    priority = models.CharField(
        max_length=16,
        choices=NotificationPriority.choices,
        default=NotificationPriority.MEDIUM,
        db_index=True,
    )
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    action_url = models.CharField(max_length=500, blank=True)

    class Meta:
        db_table = "medicore_notifications"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"[{self.priority}] {self.title} -> {self.recipient_id}"


class NotificationTemplate(HospitalScopedModel):
    """Reusable multi-channel message template scoped to a hospital."""

    code = models.CharField(max_length=80, db_index=True)
    channel = models.CharField(
        max_length=16,
        choices=NotificationChannel.choices,
        default=NotificationChannel.IN_APP,
        db_index=True,
    )
    subject_template = models.CharField(max_length=255)
    body_template = models.TextField()

    class Meta:
        db_table = "medicore_notification_templates"
        unique_together = [("hospital", "code", "channel")]
        ordering = ["code", "channel"]

    def __str__(self) -> str:
        return f"{self.code} ({self.channel})"

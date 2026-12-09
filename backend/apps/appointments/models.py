"""Appointment and AppointmentQueue models."""
from __future__ import annotations

import uuid

from common.models import HospitalScopedModel
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def generate_appointment_number() -> str:
    return f"APT-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


class Appointment(HospitalScopedModel):
    """Scheduled patient appointment with conflict protection and no-show risk tracking."""

    VISIT_TYPE_CHOICES = [
        ("CONSULTATION", "Consultation"),
        ("FOLLOW_UP", "Follow-up"),
        ("PROCEDURE", "Procedure"),
        ("TELEHEALTH", "Telehealth"),
    ]

    STATUS_CHOICES = [
        ("SCHEDULED", "Scheduled"),
        ("CHECKED_IN", "Checked In"),
        ("IN_PROGRESS", "In Progress"),
        ("COMPLETED", "Completed"),
        ("CANCELLED", "Cancelled"),
        ("NO_SHOW", "No Show"),
    ]

    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="appointments",
    )
    doctor = models.ForeignKey(
        "doctors.Doctor",
        on_delete=models.CASCADE,
        related_name="appointments",
    )
    department = models.ForeignKey(
        "hospitals.Department",
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    appointment_number = models.CharField(
        max_length=40,
        unique=True,
        db_index=True,
        blank=True,
    )
    scheduled_date = models.DateField(db_index=True)
    scheduled_time = models.TimeField()
    duration_minutes = models.PositiveIntegerField(default=15)
    visit_type = models.CharField(
        max_length=24,
        choices=VISIT_TYPE_CHOICES,
        default="CONSULTATION",
    )
    status = models.CharField(
        max_length=24,
        choices=STATUS_CHOICES,
        default="SCHEDULED",
        db_index=True,
    )
    reason = models.TextField(blank=True)
    noshow_risk_score = models.FloatField(null=True, blank=True)
    checked_in_at = models.DateTimeField(null=True, blank=True)
    cancelled_reason = models.TextField(blank=True)

    class Meta:
        db_table = "medicore_appointments"
        ordering = ["scheduled_date", "scheduled_time"]

    def clean(self) -> None:
        super().clean()
        if (
            self.doctor_id
            and self.scheduled_date
            and self.scheduled_time
            and self.status != "CANCELLED"
        ):
            conflict_qs = Appointment.objects.filter(
                doctor_id=self.doctor_id,
                scheduled_date=self.scheduled_date,
                scheduled_time=self.scheduled_time,
                is_active=True,
            ).exclude(status="CANCELLED")
            if self.pk:
                conflict_qs = conflict_qs.exclude(pk=self.pk)
            if conflict_qs.exists():
                raise ValidationError(
                    "Doctor already has a non-cancelled appointment at this date and time."
                )

    def save(self, *args, **kwargs):
        if not self.appointment_number:
            self.appointment_number = generate_appointment_number()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.appointment_number} ({self.scheduled_date} {self.scheduled_time})"


class AppointmentQueue(HospitalScopedModel):
    """Live waiting-room token queue entry created when a patient checks in."""

    QUEUE_STATUS_CHOICES = [
        ("WAITING", "Waiting"),
        ("CALLED", "Called"),
        ("IN_CONSULTATION", "In Consultation"),
        ("DONE", "Done"),
        ("SKIPPED", "Skipped"),
    ]

    appointment = models.OneToOneField(
        Appointment,
        on_delete=models.CASCADE,
        related_name="queue_entry",
    )
    token_number = models.PositiveIntegerField(db_index=True)
    queue_status = models.CharField(
        max_length=24,
        choices=QUEUE_STATUS_CHOICES,
        default="WAITING",
        db_index=True,
    )
    priority_score = models.FloatField(default=0.0, db_index=True)
    called_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "medicore_appointment_queues"
        ordering = ["-priority_score", "token_number", "created_at"]

    def __str__(self) -> str:
        return f"Token #{self.token_number} ({self.queue_status})"

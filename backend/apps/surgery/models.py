"""Models for Operation Theatres and Surgery Scheduling."""
from __future__ import annotations

import uuid

from common.models import HospitalScopedModel
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class OperationTheatre(HospitalScopedModel):
    """Hospital operation theatre / surgical suite."""

    class TheatreType(models.TextChoices):
        GENERAL = "GENERAL", "General"
        CARDIAC = "CARDIAC", "Cardiac"
        ORTHO = "ORTHO", "Orthopedic"
        NEURO = "NEURO", "Neurosurgery"
        EMERGENCY = "EMERGENCY", "Emergency"

    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        IN_USE = "IN_USE", "In Use"
        STERILIZING = "STERILIZING", "Sterilizing"
        MAINTENANCE = "MAINTENANCE", "Maintenance"

    code = models.CharField(max_length=24)
    name = models.CharField(max_length=150)
    theatre_type = models.CharField(
        max_length=24,
        choices=TheatreType.choices,
        default=TheatreType.GENERAL,
        db_index=True,
    )
    floor = models.CharField(max_length=40, blank=True)
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.AVAILABLE,
        db_index=True,
    )
    equipment_summary = models.TextField(blank=True)

    class Meta:
        db_table = "medicore_operation_theatres"
        unique_together = [("hospital", "code")]
        ordering = ["code"]

    def __str__(self) -> str:
        return f"{self.code} - {self.name} ({self.status})"


class SurgerySchedule(HospitalScopedModel):
    """Scheduled or active surgical procedure assigned to an operation theatre."""

    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        PRE_OP = "PRE_OP", "Pre-Op"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        RECOVERY = "RECOVERY", "Recovery"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    ACTIVE_CONFLICT_STATUSES = (
        Status.SCHEDULED,
        Status.PRE_OP,
        Status.IN_PROGRESS,
    )

    surgery_number = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        editable=False,
    )
    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="surgeries",
    )
    lead_surgeon = models.ForeignKey(
        "doctors.Doctor",
        on_delete=models.PROTECT,
        related_name="lead_surgeries",
    )
    anesthesiologist_name = models.CharField(max_length=150, blank=True)
    operation_theatre = models.ForeignKey(
        OperationTheatre,
        on_delete=models.PROTECT,
        related_name="surgeries",
    )
    procedure_name = models.CharField(max_length=250)
    scheduled_start = models.DateTimeField(db_index=True)
    scheduled_end = models.DateTimeField(db_index=True)
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.SCHEDULED,
        db_index=True,
    )
    pre_op_checklist_done = models.BooleanField(default=False)
    pre_op_checklist_json = models.JSONField(default=dict, blank=True)
    post_op_notes = models.TextField(blank=True)
    estimated_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        db_table = "medicore_surgery_schedules"
        ordering = ["-scheduled_start"]

    def __str__(self) -> str:
        return f"{self.surgery_number} - {self.procedure_name}"

    def clean(self) -> None:
        if self.scheduled_start and self.scheduled_end and self.scheduled_end <= self.scheduled_start:
            raise ValidationError({"scheduled_end": "Scheduled end time must be after scheduled start time."})

        if (
            self.operation_theatre_id
            and self.scheduled_start
            and self.scheduled_end
            and self.status in self.ACTIVE_CONFLICT_STATUSES
        ):
            conflict_qs = SurgerySchedule.objects.filter(
                operation_theatre_id=self.operation_theatre_id,
                is_active=True,
                status__in=self.ACTIVE_CONFLICT_STATUSES,
                scheduled_start__lt=self.scheduled_end,
                scheduled_end__gt=self.scheduled_start,
            )
            if self.pk:
                conflict_qs = conflict_qs.exclude(pk=self.pk)
            if conflict_qs.exists():
                raise ValidationError(
                    {"operation_theatre": "Operation theatre already has a conflicting surgery in this time slot."}
                )

    def save(self, *args, **kwargs):
        if not self.surgery_number:
            date_part = timezone.now().strftime("%Y%m%d")
            self.surgery_number = f"SURG-{date_part}-{uuid.uuid4().hex[:6].upper()}"
        super().save(*args, **kwargs)

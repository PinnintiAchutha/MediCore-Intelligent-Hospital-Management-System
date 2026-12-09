"""EmergencyVisit and TriageAssessment models."""
from __future__ import annotations

import uuid

from common.models import HospitalScopedModel
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


def generate_er_number() -> str:
    return f"ER-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


class EmergencyVisit(HospitalScopedModel):
    """Emergency Department patient encounter including unidentified/temporary arrivals."""

    ARRIVAL_MODE_CHOICES = [
        ("AMBULANCE", "Ambulance"),
        ("WALK_IN", "Walk-In"),
        ("POLICE", "Police"),
        ("HELICOPTER", "Helicopter"),
    ]

    STATUS_CHOICES = [
        ("TRIAGED", "Triaged"),
        ("IN_TREATMENT", "In Treatment"),
        ("ADMITTED", "Admitted"),
        ("DISCHARGED", "Discharged"),
        ("TRANSFERRED", "Transferred"),
    ]

    er_number = models.CharField(
        max_length=40,
        unique=True,
        db_index=True,
        blank=True,
    )
    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="emergency_visits",
    )
    temporary_name = models.CharField(max_length=150, blank=True)
    arrival_mode = models.CharField(
        max_length=24,
        choices=ARRIVAL_MODE_CHOICES,
        default="WALK_IN",
    )
    arrival_time = models.DateTimeField(default=timezone.now, db_index=True)
    chief_complaint = models.TextField()
    assigned_doctor = models.ForeignKey(
        "doctors.Doctor",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="emergency_visits",
    )
    status = models.CharField(
        max_length=24,
        choices=STATUS_CHOICES,
        default="TRIAGED",
        db_index=True,
    )
    disposition = models.TextField(blank=True)
    disposition_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "medicore_emergency_visits"
        ordering = ["-arrival_time"]

    def clean(self) -> None:
        super().clean()
        if not self.patient_id and not (self.temporary_name or "").strip():
            raise ValidationError(
                "Either a registered patient or a temporary_name must be provided."
            )

    def save(self, *args, **kwargs):
        if not self.er_number:
            self.er_number = generate_er_number()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.er_number} ({self.status})"


class TriageAssessment(HospitalScopedModel):
    """Emergency Severity Index (ESI 1-5) triage assessment for an ER visit."""

    ESI_LEVEL_CHOICES = [
        (1, "ESI 1 - Resuscitation"),
        (2, "ESI 2 - Emergent"),
        (3, "ESI 3 - Urgent"),
        (4, "ESI 4 - Less Urgent"),
        (5, "ESI 5 - Non-Urgent"),
    ]

    emergency_visit = models.ForeignKey(
        EmergencyVisit,
        on_delete=models.CASCADE,
        related_name="triage_assessments",
    )
    triaged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="triage_assessments",
    )
    esi_level = models.PositiveSmallIntegerField(
        choices=ESI_LEVEL_CHOICES,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        db_index=True,
    )
    pain_score = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    vital_snapshot_json = models.JSONField(default=dict, blank=True)
    red_flags = models.TextField(blank=True)
    triage_notes = models.TextField(blank=True)
    triaged_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = "medicore_triage_assessments"
        ordering = ["esi_level", "-triaged_at"]

    def __str__(self) -> str:
        return f"{self.emergency_visit.er_number} - ESI {self.esi_level}"

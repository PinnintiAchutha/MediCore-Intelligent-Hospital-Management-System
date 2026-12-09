"""OPDVisit model for outpatient consultations."""
from __future__ import annotations

import uuid

from common.models import HospitalScopedModel
from django.db import models
from django.utils import timezone


def generate_opd_visit_number() -> str:
    return f"OPD-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


class OPDVisit(HospitalScopedModel):
    """Outpatient Department visit and consultation record."""

    STATUS_CHOICES = [
        ("REGISTERED", "Registered"),
        ("WAITING", "Waiting"),
        ("IN_CONSULTATION", "In Consultation"),
        ("COMPLETED", "Completed"),
    ]

    visit_number = models.CharField(
        max_length=40,
        unique=True,
        db_index=True,
        blank=True,
    )
    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="opd_visits",
    )
    doctor = models.ForeignKey(
        "doctors.Doctor",
        on_delete=models.CASCADE,
        related_name="opd_visits",
    )
    department = models.ForeignKey(
        "hospitals.Department",
        on_delete=models.PROTECT,
        related_name="opd_visits",
    )
    appointment = models.OneToOneField(
        "appointments.Appointment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="opd_visit",
    )
    chief_complaint = models.TextField(blank=True)
    symptoms = models.TextField(blank=True)
    clinical_findings = models.TextField(blank=True)
    treatment_plan = models.TextField(blank=True)
    follow_up_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=24,
        choices=STATUS_CHOICES,
        default="REGISTERED",
        db_index=True,
    )
    consultation_started_at = models.DateTimeField(null=True, blank=True)
    consultation_ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "medicore_opd_visits"
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.visit_number:
            self.visit_number = generate_opd_visit_number()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.visit_number} ({self.status})"

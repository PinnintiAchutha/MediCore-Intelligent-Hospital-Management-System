"""IPDAdmission, IPDRoundNote, and DischargeSummary models."""
from __future__ import annotations

import uuid

from common.models import HospitalScopedModel
from django.conf import settings
from django.db import models
from django.utils import timezone


def generate_admission_number() -> str:
    return f"IPD-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


class IPDAdmission(HospitalScopedModel):
    """Inpatient hospital admission record with ward/bed assignment and status tracking."""

    ADMISSION_TYPE_CHOICES = [
        ("ELECTIVE", "Elective"),
        ("EMERGENCY", "Emergency"),
        ("TRANSFER", "Transfer"),
        ("OBSERVATION", "Observation"),
    ]

    STATUS_CHOICES = [
        ("ADMITTED", "Admitted"),
        ("CRITICAL", "Critical"),
        ("STABLE", "Stable"),
        ("DISCHARGE_PLANNED", "Discharge Planned"),
        ("DISCHARGED", "Discharged"),
    ]

    admission_number = models.CharField(
        max_length=40,
        unique=True,
        db_index=True,
        blank=True,
    )
    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="ipd_admissions",
    )
    attending_doctor = models.ForeignKey(
        "doctors.Doctor",
        on_delete=models.PROTECT,
        related_name="ipd_admissions",
    )
    department = models.ForeignKey(
        "hospitals.Department",
        on_delete=models.PROTECT,
        related_name="ipd_admissions",
    )
    ward = models.ForeignKey(
        "wards.Ward",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ipd_admissions",
    )
    bed = models.ForeignKey(
        "wards.Bed",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ipd_admissions",
    )
    admission_type = models.CharField(
        max_length=24,
        choices=ADMISSION_TYPE_CHOICES,
        default="ELECTIVE",
    )
    admission_reason = models.TextField()
    admitted_at = models.DateTimeField(default=timezone.now, db_index=True)
    expected_discharge_at = models.DateTimeField(null=True, blank=True)
    actual_discharge_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=24,
        choices=STATUS_CHOICES,
        default="ADMITTED",
        db_index=True,
    )

    class Meta:
        db_table = "medicore_ipd_admissions"
        ordering = ["-admitted_at"]

    def save(self, *args, **kwargs):
        if not self.admission_number:
            self.admission_number = generate_admission_number()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.admission_number} ({self.status})"


class IPDRoundNote(HospitalScopedModel):
    """Physician inpatient ward round clinical observation and orders note."""

    admission = models.ForeignKey(
        IPDAdmission,
        on_delete=models.CASCADE,
        related_name="round_notes",
    )
    doctor = models.ForeignKey(
        "doctors.Doctor",
        on_delete=models.PROTECT,
        related_name="ipd_round_notes",
    )
    round_datetime = models.DateTimeField(default=timezone.now, db_index=True)
    clinical_status = models.CharField(max_length=100)
    observations = models.TextField()
    orders_summary = models.TextField(blank=True)

    class Meta:
        db_table = "medicore_ipd_round_notes"
        ordering = ["-round_datetime"]

    def __str__(self) -> str:
        return f"{self.admission.admission_number} Round @ {self.round_datetime:%Y-%m-%d %H:%M}"


class DischargeSummary(HospitalScopedModel):
    """Formal inpatient discharge summary that finalizes admission discharge and bed release."""

    DISCHARGE_DISPOSITION_CHOICES = [
        ("HOME", "Discharged Home"),
        ("TRANSFER", "Transferred to Another Facility"),
        ("AMA", "Against Medical Advice"),
        ("DECEASED", "Deceased"),
    ]

    admission = models.OneToOneField(
        IPDAdmission,
        on_delete=models.CASCADE,
        related_name="discharge_summary",
    )
    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="discharge_summaries",
    )
    prepared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="prepared_discharge_summaries",
    )
    discharge_disposition = models.CharField(
        max_length=24,
        choices=DISCHARGE_DISPOSITION_CHOICES,
        default="HOME",
    )
    final_diagnosis = models.TextField()
    hospital_course = models.TextField()
    discharge_medications_summary = models.TextField(blank=True)
    follow_up_instructions = models.TextField(blank=True)
    discharge_datetime = models.DateTimeField(default=timezone.now)
    is_finalized = models.BooleanField(default=False, db_index=True)

    class Meta:
        db_table = "medicore_discharge_summaries"
        ordering = ["-discharge_datetime"]

    def __str__(self) -> str:
        return f"Discharge Summary - {self.admission.admission_number}"

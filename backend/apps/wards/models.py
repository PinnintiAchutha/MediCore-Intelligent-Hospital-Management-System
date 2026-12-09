"""Models for Ward Management and Bed Allocation."""
from __future__ import annotations

from common.models import HospitalScopedModel
from django.conf import settings
from django.db import models
from django.utils import timezone


class Ward(HospitalScopedModel):
    """Hospital ward grouping beds under a clinical department."""

    class WardType(models.TextChoices):
        GENERAL = "GENERAL", "General"
        ICU = "ICU", "Intensive Care Unit"
        NICU = "NICU", "Neonatal ICU"
        PICU = "PICU", "Pediatric ICU"
        MATERNITY = "MATERNITY", "Maternity"
        ISOLATION = "ISOLATION", "Isolation"
        SURGICAL = "SURGICAL", "Surgical"
        PRIVATE = "PRIVATE", "Private"

    class GenderPolicy(models.TextChoices):
        ANY = "ANY", "Any"
        MALE = "MALE", "Male Only"
        FEMALE = "FEMALE", "Female Only"

    department = models.ForeignKey(
        "hospitals.Department",
        on_delete=models.CASCADE,
        related_name="wards",
    )
    code = models.CharField(max_length=24)
    name = models.CharField(max_length=150)
    ward_type = models.CharField(
        max_length=24,
        choices=WardType.choices,
        default=WardType.GENERAL,
        db_index=True,
    )
    floor = models.CharField(max_length=40, blank=True)
    total_beds = models.PositiveIntegerField(default=0)
    gender_policy = models.CharField(
        max_length=16,
        choices=GenderPolicy.choices,
        default=GenderPolicy.ANY,
    )

    class Meta:
        db_table = "medicore_wards"
        unique_together = [("hospital", "code")]
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class Bed(HospitalScopedModel):
    """Individual physical bed inside a ward."""

    class BedType(models.TextChoices):
        STANDARD = "STANDARD", "Standard"
        ICU = "ICU", "ICU"
        VENTILATOR = "VENTILATOR", "Ventilator"
        ISOLATION = "ISOLATION", "Isolation"
        PEDIATRIC = "PEDIATRIC", "Pediatric"

    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        OCCUPIED = "OCCUPIED", "Occupied"
        RESERVED = "RESERVED", "Reserved"
        MAINTENANCE = "MAINTENANCE", "Maintenance"
        CLEANING = "CLEANING", "Cleaning"

    ward = models.ForeignKey(
        Ward,
        on_delete=models.CASCADE,
        related_name="beds",
    )
    bed_number = models.CharField(max_length=32)
    bed_type = models.CharField(
        max_length=24,
        choices=BedType.choices,
        default=BedType.STANDARD,
    )
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.AVAILABLE,
        db_index=True,
    )
    daily_rate = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    features_json = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "medicore_beds"
        unique_together = [("ward", "bed_number")]
        ordering = ["ward__name", "bed_number"]

    def __str__(self) -> str:
        return f"{self.ward.code}:{self.bed_number} ({self.status})"


class BedAllocation(HospitalScopedModel):
    """Tracks historical and active patient-to-bed assignments."""

    bed = models.ForeignKey(
        Bed,
        on_delete=models.CASCADE,
        related_name="allocations",
    )
    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="bed_allocations",
    )
    admission = models.ForeignKey(
        "ipd.IPDAdmission",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bed_allocations",
    )
    allocated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="bed_allocations_made",
    )
    allocated_at = models.DateTimeField(default=timezone.now, db_index=True)
    released_at = models.DateTimeField(null=True, blank=True)
    transfer_reason = models.TextField(blank=True)
    is_current = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "medicore_bed_allocations"
        ordering = ["-allocated_at"]

    def __str__(self) -> str:
        state = "CURRENT" if self.is_current else "RELEASED"
        return f"{self.bed.bed_number} -> {self.patient_id} ({state})"

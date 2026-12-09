"""Models for Multi-Hospital, Department, and System Configuration management."""
from __future__ import annotations

from common.models import HospitalScopedModel, TimeStampedModel
from django.db import models


class Hospital(TimeStampedModel):
    """Represents a hospital facility in the multi-tenant MediCore network."""

    code = models.CharField(max_length=24, unique=True, db_index=True)
    name = models.CharField(max_length=200)
    license_number = models.CharField(max_length=80, unique=True)
    hospital_type = models.CharField(
        max_length=40,
        choices=[
            ("GENERAL", "General Hospital"),
            ("SPECIALTY", "Specialty Center"),
            ("TEACHING", "Teaching Hospital"),
            ("CLINIC", "Outpatient Clinic"),
        ],
        default="GENERAL",
    )
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    country = models.CharField(max_length=100, default="India")
    postal_code = models.CharField(max_length=20, blank=True)
    phone = models.CharField(max_length=32)
    email = models.EmailField()
    website = models.URLField(blank=True)
    bed_capacity = models.PositiveIntegerField(default=100)
    icu_capacity = models.PositiveIntegerField(default=20)
    emergency_24x7 = models.BooleanField(default=True)
    accreditation = models.CharField(max_length=100, blank=True, default="NABH")
    timezone = models.CharField(max_length=64, default="UTC")

    class Meta:
        db_table = "medicore_hospitals"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class Department(HospitalScopedModel):
    """Clinical or operational department within a hospital."""

    DEPARTMENT_TYPES = [
        ("CLINICAL", "Clinical"),
        ("DIAGNOSTIC", "Diagnostic"),
        ("SURGICAL", "Surgical"),
        ("EMERGENCY", "Emergency"),
        ("PHARMACY", "Pharmacy"),
        ("ADMINISTRATIVE", "Administrative"),
        ("SUPPORT", "Support"),
    ]

    code = models.CharField(max_length=24)
    name = models.CharField(max_length=150)
    department_type = models.CharField(max_length=32, choices=DEPARTMENT_TYPES, default="CLINICAL")
    head_name = models.CharField(max_length=150, blank=True)
    floor = models.CharField(max_length=40, blank=True)
    phone_extension = models.CharField(max_length=20, blank=True)
    annual_budget = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "medicore_departments"
        unique_together = [("hospital", "code")]
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.hospital.code}:{self.name}"


class SystemConfiguration(TimeStampedModel):
    """Global or hospital-specific key-value configuration store."""

    CATEGORIES = [
        ("GENERAL", "General"),
        ("SECURITY", "Security"),
        ("BILLING", "Billing"),
        ("CLINICAL", "Clinical"),
        ("AI_ML", "AI & Analytics"),
        ("NOTIFICATIONS", "Notifications"),
    ]

    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="configurations",
    )
    key = models.CharField(max_length=120, db_index=True)
    value_json = models.JSONField(default=dict)
    category = models.CharField(max_length=32, choices=CATEGORIES, default="GENERAL")
    is_sensitive = models.BooleanField(default=False)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "medicore_system_configurations"
        unique_together = [("hospital", "key")]
        ordering = ["category", "key"]

    def __str__(self) -> str:
        scope = self.hospital.code if self.hospital else "GLOBAL"
        return f"[{scope}] {self.key}"

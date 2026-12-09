"""Radiology imaging orders and diagnostic imaging record models."""
from __future__ import annotations

import uuid

from common.models import HospitalScopedModel
from common.validators import validate_uploaded_file
from django.conf import settings
from django.db import models
from django.utils import timezone


class ImagingModality(models.TextChoices):
    XRAY = "XRAY", "X-Ray"
    CT = "CT", "CT Scan"
    MRI = "MRI", "MRI"
    ULTRASOUND = "ULTRASOUND", "Ultrasound"
    MAMMOGRAPHY = "MAMMOGRAPHY", "Mammography"
    PET = "PET", "PET Scan"


class OrderPriority(models.TextChoices):
    ROUTINE = "ROUTINE", "Routine"
    URGENT = "URGENT", "Urgent"
    STAT = "STAT", "STAT"


class RadiologyOrderStatus(models.TextChoices):
    ORDERED = "ORDERED", "Ordered"
    SCHEDULED = "SCHEDULED", "Scheduled"
    COMPLETED = "COMPLETED", "Completed"
    REPORTED = "REPORTED", "Reported"
    CANCELLED = "CANCELLED", "Cancelled"


class RadiologyOrder(HospitalScopedModel):
    """Diagnostic imaging order for a patient."""

    order_number = models.CharField(
        max_length=40,
        unique=True,
        db_index=True,
        blank=True,
    )
    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="radiology_orders",
    )
    ordered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ordered_radiology_studies",
    )
    modality = models.CharField(
        max_length=24,
        choices=ImagingModality.choices,
        default=ImagingModality.XRAY,
        db_index=True,
    )
    body_part = models.CharField(max_length=120)
    clinical_indication = models.TextField(blank=True)
    priority = models.CharField(
        max_length=16,
        choices=OrderPriority.choices,
        default=OrderPriority.ROUTINE,
        db_index=True,
    )
    status = models.CharField(
        max_length=24,
        choices=RadiologyOrderStatus.choices,
        default=RadiologyOrderStatus.ORDERED,
        db_index=True,
    )
    scheduled_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        db_table = "medicore_radiology_orders"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.order_number or str(self.id)

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = (
                f"RAD-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
            )
        super().save(*args, **kwargs)


class ImagingRecord(HospitalScopedModel):
    """Acquired imaging study metadata, attached scan file, and radiologist report."""

    radiology_order = models.OneToOneField(
        RadiologyOrder,
        on_delete=models.CASCADE,
        related_name="imaging_record",
    )
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="performed_imaging_records",
    )
    radiologist = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reported_imaging_records",
    )
    study_uid = models.CharField(
        max_length=128,
        unique=True,
        db_index=True,
        blank=True,
    )
    findings = models.TextField(blank=True)
    impression = models.TextField(blank=True)
    image_file = models.FileField(
        upload_to="radiology/images/%Y/%m/",
        null=True,
        blank=True,
        validators=[validate_uploaded_file],
    )
    report_generated_at = models.DateTimeField(null=True, blank=True)
    is_critical = models.BooleanField(default=False, db_index=True)

    class Meta:
        db_table = "medicore_imaging_records"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.radiology_order.order_number} ({self.study_uid})"

    @property
    def patient(self):
        return self.radiology_order.patient

    def save(self, *args, **kwargs):
        if not self.hospital_id and self.radiology_order_id:
            self.hospital_id = self.radiology_order.hospital_id
        if not self.study_uid:
            ts = timezone.now().strftime("%Y%m%d%H%M%S")
            rand_num = int(uuid.uuid4().hex[:8], 16)
            self.study_uid = f"1.2.826.0.1.3680043.8.498.{ts}.{rand_num}"
        super().save(*args, **kwargs)

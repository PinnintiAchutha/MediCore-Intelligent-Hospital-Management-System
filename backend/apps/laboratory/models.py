"""Laboratory test catalog, order workflow, and diagnostic result models."""
from __future__ import annotations

import uuid

from common.models import HospitalScopedModel
from django.conf import settings
from django.db import models
from django.utils import timezone


class LabTestCategory(models.TextChoices):
    HEMATOLOGY = "HEMATOLOGY", "Hematology"
    BIOCHEMISTRY = "BIOCHEMISTRY", "Biochemistry"
    MICROBIOLOGY = "MICROBIOLOGY", "Microbiology"
    PATHOLOGY = "PATHOLOGY", "Pathology"
    SEROLOGY = "SEROLOGY", "Serology"


class OrderPriority(models.TextChoices):
    ROUTINE = "ROUTINE", "Routine"
    URGENT = "URGENT", "Urgent"
    STAT = "STAT", "STAT"


class LabOrderStatus(models.TextChoices):
    ORDERED = "ORDERED", "Ordered"
    SAMPLE_COLLECTED = "SAMPLE_COLLECTED", "Sample Collected"
    IN_PROGRESS = "IN_PROGRESS", "In Progress"
    COMPLETED = "COMPLETED", "Completed"
    VERIFIED = "VERIFIED", "Verified"
    CANCELLED = "CANCELLED", "Cancelled"


class LabTestCatalog(HospitalScopedModel):
    """Hospital-scoped directory of available laboratory tests."""

    code = models.CharField(max_length=40, db_index=True)
    name = models.CharField(max_length=200, db_index=True)
    category = models.CharField(
        max_length=32,
        choices=LabTestCategory.choices,
        default=LabTestCategory.HEMATOLOGY,
        db_index=True,
    )
    sample_type = models.CharField(max_length=100, default="Blood")
    normal_range_text = models.CharField(max_length=200, blank=True)
    unit = models.CharField(max_length=50, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    turnaround_hours = models.PositiveIntegerField(default=24)

    class Meta:
        db_table = "medicore_lab_test_catalog"
        unique_together = [("hospital", "code")]
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class LabOrder(HospitalScopedModel):
    """Laboratory diagnostic order for a patient."""

    order_number = models.CharField(
        max_length=40,
        unique=True,
        db_index=True,
        blank=True,
    )
    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="lab_orders",
    )
    ordered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ordered_lab_tests",
    )
    test = models.ForeignKey(
        LabTestCatalog,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    priority = models.CharField(
        max_length=16,
        choices=OrderPriority.choices,
        default=OrderPriority.ROUTINE,
        db_index=True,
    )
    status = models.CharField(
        max_length=24,
        choices=LabOrderStatus.choices,
        default=LabOrderStatus.ORDERED,
        db_index=True,
    )
    sample_barcode = models.CharField(max_length=64, blank=True, db_index=True)
    sample_collected_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    clinical_notes = models.TextField(blank=True)

    class Meta:
        db_table = "medicore_lab_orders"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.order_number or str(self.id)

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = (
                f"LAB-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
            )
        super().save(*args, **kwargs)


class LabResult(HospitalScopedModel):
    """Diagnostic result and verification record tied to a LabOrder."""

    lab_order = models.OneToOneField(
        LabOrder,
        on_delete=models.CASCADE,
        related_name="result",
    )
    result_value = models.CharField(max_length=255)
    reference_range = models.CharField(max_length=200, blank=True)
    unit = models.CharField(max_length=50, blank=True)
    is_abnormal = models.BooleanField(default=False, db_index=True)
    interpretation = models.TextField(blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_lab_results",
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    report_generated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "medicore_lab_results"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Result for {self.lab_order.order_number}"

    @property
    def patient(self):
        return self.lab_order.patient

    def save(self, *args, **kwargs):
        if not self.hospital_id and self.lab_order_id:
            self.hospital_id = self.lab_order.hospital_id
        super().save(*args, **kwargs)

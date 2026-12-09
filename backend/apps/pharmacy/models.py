"""Pharmacy inventory, batch tracking, prescriptions, and dispensing models."""
from __future__ import annotations

import uuid

from common.models import HospitalScopedModel
from django.conf import settings
from django.db import models
from django.db.models import Sum
from django.utils import timezone


class DosageForm(models.TextChoices):
    TABLET = "TABLET", "Tablet"
    CAPSULE = "CAPSULE", "Capsule"
    SYRUP = "SYRUP", "Syrup"
    INJECTION = "INJECTION", "Injection"
    OINTMENT = "OINTMENT", "Ointment"
    INHALER = "INHALER", "Inhaler"


class PrescriptionStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    PARTIALLY_DISPENSED = "PARTIALLY_DISPENSED", "Partially Dispensed"
    DISPENSED = "DISPENSED", "Dispensed"
    CANCELLED = "CANCELLED", "Cancelled"


class Medicine(HospitalScopedModel):
    """Master medicine catalog entry scoped to a hospital."""

    sku = models.CharField(max_length=64, db_index=True)
    name = models.CharField(max_length=200, db_index=True)
    generic_name = models.CharField(max_length=200, blank=True, db_index=True)
    category = models.CharField(max_length=100, blank=True, db_index=True)
    dosage_form = models.CharField(
        max_length=32,
        choices=DosageForm.choices,
        default=DosageForm.TABLET,
    )
    strength = models.CharField(max_length=64, blank=True)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    reorder_level = models.PositiveIntegerField(default=10)
    current_stock = models.PositiveIntegerField(default=0)
    manufacturer = models.CharField(max_length=200, blank=True)
    requires_prescription = models.BooleanField(default=True)
    interaction_warnings = models.TextField(blank=True)

    class Meta:
        db_table = "medicore_medicines"
        unique_together = [("hospital", "sku")]
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.sku} - {self.name}"

    def sync_stock_from_batches(self) -> int:
        """Recompute current_stock from all active batches for this medicine."""
        total = (
            self.batches.filter(is_active=True).aggregate(total=Sum("quantity_remaining"))["total"]
            or 0
        )
        self.current_stock = total
        self.save(update_fields=["current_stock", "updated_at"])
        return total


class MedicineBatch(HospitalScopedModel):
    """Batch-level stock and expiry tracking for a medicine."""

    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.CASCADE,
        related_name="batches",
    )
    batch_number = models.CharField(max_length=80, db_index=True)
    quantity_received = models.PositiveIntegerField()
    quantity_remaining = models.PositiveIntegerField()
    expiry_date = models.DateField(db_index=True)
    cost_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    supplier_name = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = "medicore_medicine_batches"
        unique_together = [("hospital", "medicine", "batch_number")]
        ordering = ["expiry_date", "created_at"]

    def __str__(self) -> str:
        return f"{self.medicine.name} [{self.batch_number}]"

    def save(self, *args, **kwargs):
        if not self.hospital_id and self.medicine_id:
            self.hospital_id = self.medicine.hospital_id
        super().save(*args, **kwargs)
        self.medicine.sync_stock_from_batches()

    def delete(self, *args, **kwargs):
        medicine = self.medicine
        result = super().delete(*args, **kwargs)
        medicine.sync_stock_from_batches()
        return result


class Prescription(HospitalScopedModel):
    """Medication prescription issued by a doctor for a patient."""

    prescription_number = models.CharField(
        max_length=40,
        unique=True,
        db_index=True,
        blank=True,
    )
    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="prescriptions",
    )
    doctor = models.ForeignKey(
        "doctors.Doctor",
        on_delete=models.CASCADE,
        related_name="prescriptions",
    )
    opd_visit = models.ForeignKey(
        "opd.OPDVisit",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="prescriptions",
    )
    ipd_admission = models.ForeignKey(
        "ipd.IPDAdmission",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="prescriptions",
    )
    status = models.CharField(
        max_length=32,
        choices=PrescriptionStatus.choices,
        default=PrescriptionStatus.PENDING,
        db_index=True,
    )
    notes = models.TextField(blank=True)
    prescribed_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = "medicore_prescriptions"
        ordering = ["-prescribed_at", "-created_at"]

    def __str__(self) -> str:
        return self.prescription_number or str(self.id)

    def save(self, *args, **kwargs):
        if not self.prescription_number:
            self.prescription_number = (
                f"RX-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
            )
        super().save(*args, **kwargs)


class PrescriptionItem(HospitalScopedModel):
    """Individual prescribed medicine line item within a prescription."""

    prescription = models.ForeignKey(
        Prescription,
        on_delete=models.CASCADE,
        related_name="items",
    )
    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.PROTECT,
        related_name="prescription_items",
    )
    dosage = models.CharField(max_length=100)
    frequency = models.CharField(max_length=100)
    duration_days = models.PositiveIntegerField(default=1)
    quantity_prescribed = models.PositiveIntegerField()
    quantity_dispensed = models.PositiveIntegerField(default=0)
    instructions = models.TextField(blank=True)

    class Meta:
        db_table = "medicore_prescription_items"
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"{self.prescription.prescription_number}: {self.medicine.name}"

    @property
    def patient(self):
        return self.prescription.patient

    def save(self, *args, **kwargs):
        if not self.hospital_id and self.prescription_id:
            self.hospital_id = self.prescription.hospital_id
        super().save(*args, **kwargs)


class PharmacyDispense(HospitalScopedModel):
    """Audit record of a pharmacy dispensing transaction for a prescription."""

    prescription = models.ForeignKey(
        Prescription,
        on_delete=models.CASCADE,
        related_name="dispenses",
    )
    dispensed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pharmacy_dispenses",
    )
    dispensed_at = models.DateTimeField(default=timezone.now, db_index=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    counseling_notes = models.TextField(blank=True)

    class Meta:
        db_table = "medicore_pharmacy_dispenses"
        ordering = ["-dispensed_at", "-created_at"]

    def __str__(self) -> str:
        return f"Dispense {self.prescription.prescription_number} ({self.total_amount})"

    @property
    def patient(self):
        return self.prescription.patient

    def save(self, *args, **kwargs):
        if not self.hospital_id and self.prescription_id:
            self.hospital_id = self.prescription.hospital_id
        super().save(*args, **kwargs)

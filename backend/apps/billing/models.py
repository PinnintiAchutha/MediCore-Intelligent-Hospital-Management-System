"""Models for Billing, Invoices, Line Items, and Payments."""
from __future__ import annotations

import uuid
from decimal import Decimal

from common.models import HospitalScopedModel
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Sum
from django.utils import timezone


def _generate_ref(prefix: str) -> str:
    stamp = timezone.now().strftime("%Y%m%d")
    return f"{prefix}-{stamp}-{uuid.uuid4().hex[:6].upper()}"


class Invoice(HospitalScopedModel):
    """Patient invoice scoped to a hospital and clinical/service encounter."""

    ENCOUNTER_TYPES = [
        ("OPD", "Outpatient (OPD)"),
        ("IPD", "Inpatient (IPD)"),
        ("ER", "Emergency (ER)"),
        ("PHARMACY", "Pharmacy"),
        ("LAB", "Laboratory"),
        ("RADIOLOGY", "Radiology"),
        ("SURGERY", "Surgery"),
    ]

    STATUS_CHOICES = [
        ("DRAFT", "Draft"),
        ("ISSUED", "Issued"),
        ("PARTIALLY_PAID", "Partially Paid"),
        ("PAID", "Paid"),
        ("OVERDUE", "Overdue"),
        ("CANCELLED", "Cancelled"),
        ("REFUNDED", "Refunded"),
    ]

    invoice_number = models.CharField(max_length=40, unique=True, db_index=True, blank=True)
    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.PROTECT,
        related_name="invoices",
    )
    encounter_type = models.CharField(max_length=20, choices=ENCOUNTER_TYPES, default="OPD")
    encounter_ref = models.CharField(max_length=80, blank=True, db_index=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="DRAFT", db_index=True)
    due_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "medicore_invoices"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.invoice_number} ({self.status})"

    @property
    def balance_due(self) -> Decimal:
        return max(Decimal("0.00"), (self.total_amount or Decimal("0.00")) - (self.paid_amount or Decimal("0.00")))

    def clean(self) -> None:
        if self.discount_amount < 0 or self.tax_amount < 0 or self.paid_amount < 0:
            raise ValidationError("Invoice monetary amounts cannot be negative.")

    def recalculate_totals(self, save: bool = True) -> None:
        agg = self.line_items.filter(is_active=True).aggregate(total=Sum("line_total"))
        subtotal = agg["total"] or Decimal("0.00")
        self.subtotal = Decimal(subtotal).quantize(Decimal("0.01"))
        discount = Decimal(self.discount_amount or Decimal("0.00"))
        tax = Decimal(self.tax_amount or Decimal("0.00"))
        self.total_amount = max(Decimal("0.00"), self.subtotal - discount + tax).quantize(Decimal("0.01"))
        if save:
            self.save(update_fields=["subtotal", "total_amount", "updated_at"])

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            candidate = _generate_ref("INV")
            while Invoice.objects.filter(invoice_number=candidate).exists():
                candidate = _generate_ref("INV")
            self.invoice_number = candidate
        discount = Decimal(self.discount_amount or Decimal("0.00"))
        tax = Decimal(self.tax_amount or Decimal("0.00"))
        subtotal = Decimal(self.subtotal or Decimal("0.00"))
        self.total_amount = max(Decimal("0.00"), subtotal - discount + tax).quantize(Decimal("0.01"))
        super().save(*args, **kwargs)


class InvoiceLineItem(HospitalScopedModel):
    """Billable service or item line attached to an invoice."""

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name="line_items",
    )
    service_type = models.CharField(max_length=60)
    description = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("1.00"))
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    line_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        db_table = "medicore_invoice_line_items"
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"{self.invoice.invoice_number}: {self.description}"

    @property
    def patient(self):
        return self.invoice.patient

    def clean(self) -> None:
        if self.quantity <= 0:
            raise ValidationError("Line item quantity must be greater than zero.")
        if self.unit_price < 0:
            raise ValidationError("Line item unit price cannot be negative.")

    def save(self, *args, **kwargs):
        if self.hospital_id is None and self.invoice_id:
            self.hospital_id = self.invoice.hospital_id
        self.line_total = (Decimal(self.quantity) * Decimal(self.unit_price)).quantize(Decimal("0.01"))
        super().save(*args, **kwargs)
        self.invoice.recalculate_totals(save=True)

    def delete(self, *args, **kwargs):
        invoice = self.invoice
        result = super().delete(*args, **kwargs)
        invoice.recalculate_totals(save=True)
        return result


class Payment(HospitalScopedModel):
    """Payment transaction recorded against a patient invoice."""

    PAYMENT_METHODS = [
        ("CASH", "Cash"),
        ("CARD", "Card"),
        ("UPI", "UPI"),
        ("BANK_TRANSFER", "Bank Transfer"),
        ("INSURANCE", "Insurance"),
    ]

    STATUS_CHOICES = [
        ("COMPLETED", "Completed"),
        ("REFUNDED", "Refunded"),
        ("FAILED", "Failed"),
    ]

    payment_number = models.CharField(max_length=40, unique=True, db_index=True, blank=True)
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name="payments",
    )
    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.PROTECT,
        related_name="payments",
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=24, choices=PAYMENT_METHODS, default="CASH")
    transaction_ref = models.CharField(max_length=120, blank=True, db_index=True)
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="received_payments",
    )
    paid_at = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="COMPLETED", db_index=True)

    class Meta:
        db_table = "medicore_payments"
        ordering = ["-paid_at", "-created_at"]

    def __str__(self) -> str:
        return f"{self.payment_number} - {self.amount} ({self.status})"

    def clean(self) -> None:
        if self.amount <= 0:
            raise ValidationError("Payment amount must be greater than zero.")

    def save(self, *args, **kwargs):
        if self.hospital_id is None and self.invoice_id:
            self.hospital_id = self.invoice.hospital_id
        if self.patient_id is None and self.invoice_id:
            self.patient_id = self.invoice.patient_id
        if not self.payment_number:
            candidate = _generate_ref("PAY")
            while Payment.objects.filter(payment_number=candidate).exists():
                candidate = _generate_ref("PAY")
            self.payment_number = candidate
        super().save(*args, **kwargs)

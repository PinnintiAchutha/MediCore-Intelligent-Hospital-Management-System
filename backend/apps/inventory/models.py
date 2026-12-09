"""Models for Suppliers, Inventory Items, Purchase Orders, and Stock Transactions."""
from __future__ import annotations

import uuid
from decimal import Decimal

from common.models import HospitalScopedModel
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import DecimalField, ExpressionWrapper, F, Sum
from django.utils import timezone


def _generate_po_number() -> str:
    stamp = timezone.now().strftime("%Y%m%d")
    return f"PO-{stamp}-{uuid.uuid4().hex[:6].upper()}"


class Supplier(HospitalScopedModel):
    """Vendor supplying medical consumables, equipment, or general inventory."""

    code = models.CharField(max_length=32, db_index=True)
    name = models.CharField(max_length=200)
    contact_person = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=32, blank=True)
    address = models.TextField(blank=True)
    tax_id = models.CharField(max_length=64, blank=True)
    rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=Decimal("5.00"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("5.00"))],
    )
    payment_terms = models.CharField(max_length=120, blank=True, default="NET_30")

    class Meta:
        db_table = "medicore_suppliers"
        unique_together = [("hospital", "code")]
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class InventoryItem(HospitalScopedModel):
    """Tracked hospital inventory stock keeping unit (SKU)."""

    CATEGORIES = [
        ("CONSUMABLE", "Consumable"),
        ("EQUIPMENT", "Equipment"),
        ("SURGICAL", "Surgical"),
        ("LINEN", "Linen"),
        ("IT", "IT"),
        ("GENERAL", "General"),
    ]

    sku = models.CharField(max_length=60, db_index=True)
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=24, choices=CATEGORIES, default="GENERAL", db_index=True)
    unit = models.CharField(max_length=32, default="UNIT")
    current_stock = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    reorder_level = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("10.00"))
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    location = models.CharField(max_length=120, blank=True)

    class Meta:
        db_table = "medicore_inventory_items"
        unique_together = [("hospital", "sku")]
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.sku} - {self.name}"

    @property
    def is_low_stock(self) -> bool:
        return self.current_stock <= self.reorder_level

    def clean(self) -> None:
        if self.current_stock < 0 or self.reorder_level < 0 or self.unit_cost < 0:
            raise ValidationError("Stock, reorder level, and unit cost cannot be negative.")


class PurchaseOrder(HospitalScopedModel):
    """Procurement order raised against a supplier."""

    STATUS_CHOICES = [
        ("DRAFT", "Draft"),
        ("SUBMITTED", "Submitted"),
        ("APPROVED", "Approved"),
        ("RECEIVED", "Received"),
        ("CANCELLED", "Cancelled"),
    ]

    po_number = models.CharField(max_length=40, unique=True, db_index=True, blank=True)
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="purchase_orders",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_purchase_orders",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_purchase_orders",
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="DRAFT", db_index=True)
    expected_delivery_date = models.DateField(null=True, blank=True)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        db_table = "medicore_purchase_orders"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.po_number} ({self.status})"

    def recalculate_total(self, save: bool = True) -> None:
        agg = self.items.filter(is_active=True).aggregate(
            total=Sum(
                ExpressionWrapper(
                    F("quantity_ordered") * F("unit_cost"),
                    output_field=DecimalField(max_digits=14, decimal_places=2),
                )
            )
        )
        self.total_amount = Decimal(agg["total"] or Decimal("0.00")).quantize(Decimal("0.01"))
        if save:
            self.save(update_fields=["total_amount", "updated_at"])

    def save(self, *args, **kwargs):
        if not self.po_number:
            candidate = _generate_po_number()
            while PurchaseOrder.objects.filter(po_number=candidate).exists():
                candidate = _generate_po_number()
            self.po_number = candidate
        super().save(*args, **kwargs)


class PurchaseOrderItem(HospitalScopedModel):
    """Line item inside a procurement purchase order."""

    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name="items",
    )
    item = models.ForeignKey(
        InventoryItem,
        on_delete=models.PROTECT,
        related_name="po_items",
    )
    quantity_ordered = models.DecimalField(max_digits=12, decimal_places=2)
    quantity_received = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = "medicore_purchase_order_items"
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"{self.purchase_order.po_number}: {self.item.sku} x {self.quantity_ordered}"

    def clean(self) -> None:
        if self.quantity_ordered <= 0:
            raise ValidationError("Ordered quantity must be greater than zero.")
        if self.quantity_received < 0 or self.unit_cost < 0:
            raise ValidationError("Received quantity and unit cost cannot be negative.")

    def save(self, *args, **kwargs):
        if self.hospital_id is None and self.purchase_order_id:
            self.hospital_id = self.purchase_order.hospital_id
        super().save(*args, **kwargs)
        self.purchase_order.recalculate_total(save=True)

    def delete(self, *args, **kwargs):
        po = self.purchase_order
        result = super().delete(*args, **kwargs)
        po.recalculate_total(save=True)
        return result


class StockTransaction(HospitalScopedModel):
    """Immutable-style audit ledger for stock receipts, issues, and adjustments."""

    TRANSACTION_TYPES = [
        ("IN", "Stock In"),
        ("OUT", "Stock Out"),
        ("ADJUSTMENT", "Adjustment"),
    ]

    item = models.ForeignKey(
        InventoryItem,
        on_delete=models.PROTECT,
        related_name="transactions",
    )
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES, db_index=True)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    reference_number = models.CharField(max_length=80, blank=True, db_index=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_transactions",
    )
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "medicore_stock_transactions"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.transaction_type} {self.quantity} ({self.item.sku})"

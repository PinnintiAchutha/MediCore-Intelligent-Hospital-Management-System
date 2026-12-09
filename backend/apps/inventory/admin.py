"""Django Admin configuration for inventory models."""
from __future__ import annotations

from django.contrib import admin

from apps.inventory.models import (
    InventoryItem,
    PurchaseOrder,
    PurchaseOrderItem,
    StockTransaction,
    Supplier,
)


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "contact_person", "email", "phone", "rating", "payment_terms", "hospital", "is_active")
    list_filter = ("hospital", "is_active")
    search_fields = ("code", "name", "contact_person", "email", "tax_id")
    ordering = ("name",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = (
        "sku",
        "name",
        "category",
        "unit",
        "current_stock",
        "reorder_level",
        "unit_cost",
        "location",
        "hospital",
        "is_active",
    )
    list_filter = ("category", "hospital", "is_active")
    search_fields = ("sku", "name", "location")
    ordering = ("name",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = (
        "po_number",
        "supplier",
        "status",
        "total_amount",
        "expected_delivery_date",
        "created_by",
        "approved_by",
        "hospital",
    )
    list_filter = ("status", "hospital", "is_active")
    search_fields = ("po_number", "supplier__name", "supplier__code")
    ordering = ("-created_at",)
    readonly_fields = ("id", "po_number", "created_at", "updated_at")


@admin.register(PurchaseOrderItem)
class PurchaseOrderItemAdmin(admin.ModelAdmin):
    list_display = ("purchase_order", "item", "quantity_ordered", "quantity_received", "unit_cost", "is_active")
    list_filter = ("hospital", "is_active")
    search_fields = ("purchase_order__po_number", "item__sku", "item__name")
    ordering = ("-created_at",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(StockTransaction)
class StockTransactionAdmin(admin.ModelAdmin):
    list_display = ("item", "transaction_type", "quantity", "reference_number", "performed_by", "hospital", "created_at")
    list_filter = ("transaction_type", "hospital", "is_active")
    search_fields = ("item__sku", "item__name", "reference_number")
    ordering = ("-created_at",)
    readonly_fields = ("id", "created_at", "updated_at")

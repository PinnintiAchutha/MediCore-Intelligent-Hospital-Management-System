"""Django Admin configuration for billing models."""
from __future__ import annotations

from django.contrib import admin

from apps.billing.models import Invoice, InvoiceLineItem, Payment


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = (
        "invoice_number",
        "patient",
        "encounter_type",
        "total_amount",
        "paid_amount",
        "status",
        "due_date",
        "hospital",
        "is_active",
    )
    list_filter = ("status", "encounter_type", "due_date", "hospital", "is_active")
    search_fields = ("invoice_number", "encounter_ref", "patient__mrn", "patient__first_name", "patient__last_name")
    ordering = ("-created_at",)
    readonly_fields = ("id", "invoice_number", "created_at", "updated_at")


@admin.register(InvoiceLineItem)
class InvoiceLineItemAdmin(admin.ModelAdmin):
    list_display = ("invoice", "service_type", "description", "quantity", "unit_price", "line_total", "is_active")
    list_filter = ("service_type", "hospital", "is_active")
    search_fields = ("invoice__invoice_number", "description", "service_type")
    ordering = ("-created_at",)
    readonly_fields = ("id", "line_total", "created_at", "updated_at")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "payment_number",
        "invoice",
        "patient",
        "amount",
        "payment_method",
        "status",
        "paid_at",
        "hospital",
    )
    list_filter = ("payment_method", "status", "paid_at", "hospital", "is_active")
    search_fields = ("payment_number", "transaction_ref", "invoice__invoice_number", "patient__mrn")
    ordering = ("-paid_at",)
    readonly_fields = ("id", "payment_number", "created_at", "updated_at")

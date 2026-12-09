"""Django Admin configuration for pharmacy models."""
from __future__ import annotations

from django.contrib import admin

from apps.pharmacy.models import (
    Medicine,
    MedicineBatch,
    PharmacyDispense,
    Prescription,
    PrescriptionItem,
)


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = (
        "sku",
        "name",
        "generic_name",
        "dosage_form",
        "current_stock",
        "reorder_level",
        "unit_price",
        "hospital",
        "is_active",
    )
    list_filter = ("dosage_form", "category", "requires_prescription", "hospital", "is_active")
    search_fields = ("sku", "name", "generic_name", "manufacturer")
    ordering = ("name",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(MedicineBatch)
class MedicineBatchAdmin(admin.ModelAdmin):
    list_display = (
        "medicine",
        "batch_number",
        "quantity_received",
        "quantity_remaining",
        "expiry_date",
        "supplier_name",
        "hospital",
        "is_active",
    )
    list_filter = ("expiry_date", "hospital", "is_active")
    search_fields = ("batch_number", "medicine__sku", "medicine__name", "supplier_name")
    ordering = ("expiry_date",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    list_display = ("prescription_number", "patient", "doctor", "status", "prescribed_at", "hospital", "is_active")
    list_filter = ("status", "hospital", "is_active", "prescribed_at")
    search_fields = ("prescription_number", "patient__mrn", "patient__first_name", "doctor__user__last_name")
    ordering = ("-prescribed_at",)
    readonly_fields = ("id", "prescription_number", "created_at", "updated_at")


@admin.register(PrescriptionItem)
class PrescriptionItemAdmin(admin.ModelAdmin):
    list_display = (
        "prescription",
        "medicine",
        "dosage",
        "frequency",
        "quantity_prescribed",
        "quantity_dispensed",
        "is_active",
    )
    list_filter = ("hospital", "is_active")
    search_fields = ("prescription__prescription_number", "medicine__name", "medicine__sku")
    ordering = ("-created_at",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(PharmacyDispense)
class PharmacyDispenseAdmin(admin.ModelAdmin):
    list_display = ("prescription", "dispensed_by", "dispensed_at", "total_amount", "hospital", "is_active")
    list_filter = ("hospital", "dispensed_at", "is_active")
    search_fields = ("prescription__prescription_number", "dispensed_by__email")
    ordering = ("-dispensed_at",)
    readonly_fields = ("id", "created_at", "updated_at")

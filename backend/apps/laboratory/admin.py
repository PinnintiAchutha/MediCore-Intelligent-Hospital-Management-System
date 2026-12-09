"""Django Admin configuration for laboratory models."""
from __future__ import annotations

from django.contrib import admin

from apps.laboratory.models import LabOrder, LabResult, LabTestCatalog


@admin.register(LabTestCatalog)
class LabTestCatalogAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "category", "sample_type", "price", "turnaround_hours", "hospital", "is_active")
    list_filter = ("category", "hospital", "is_active")
    search_fields = ("code", "name", "sample_type")
    ordering = ("name",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(LabOrder)
class LabOrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "patient",
        "test",
        "priority",
        "status",
        "ordered_by",
        "sample_barcode",
        "hospital",
        "created_at",
    )
    list_filter = ("priority", "status", "hospital", "is_active")
    search_fields = ("order_number", "sample_barcode", "patient__mrn", "test__code", "test__name")
    ordering = ("-created_at",)
    readonly_fields = ("id", "order_number", "created_at", "updated_at")


@admin.register(LabResult)
class LabResultAdmin(admin.ModelAdmin):
    list_display = (
        "lab_order",
        "result_value",
        "unit",
        "is_abnormal",
        "verified_by",
        "verified_at",
        "hospital",
        "is_active",
    )
    list_filter = ("is_abnormal", "hospital", "is_active")
    search_fields = ("lab_order__order_number", "result_value", "lab_order__patient__mrn")
    ordering = ("-created_at",)
    readonly_fields = ("id", "created_at", "updated_at")

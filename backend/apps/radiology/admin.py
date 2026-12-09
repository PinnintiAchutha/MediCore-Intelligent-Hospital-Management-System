"""Django Admin configuration for radiology models."""
from __future__ import annotations

from django.contrib import admin

from apps.radiology.models import ImagingRecord, RadiologyOrder


@admin.register(RadiologyOrder)
class RadiologyOrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "patient",
        "modality",
        "body_part",
        "priority",
        "status",
        "scheduled_at",
        "hospital",
    )
    list_filter = ("modality", "priority", "status", "hospital", "is_active")
    search_fields = ("order_number", "body_part", "patient__mrn", "patient__first_name")
    ordering = ("-created_at",)
    readonly_fields = ("id", "order_number", "created_at", "updated_at")


@admin.register(ImagingRecord)
class ImagingRecordAdmin(admin.ModelAdmin):
    list_display = (
        "radiology_order",
        "study_uid",
        "performed_by",
        "radiologist",
        "is_critical",
        "report_generated_at",
        "hospital",
    )
    list_filter = ("is_critical", "hospital", "is_active")
    search_fields = ("study_uid", "radiology_order__order_number", "findings", "impression")
    ordering = ("-created_at",)
    readonly_fields = ("id", "study_uid", "created_at", "updated_at")

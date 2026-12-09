"""Django Admin configuration for ipd models."""
from __future__ import annotations

from django.contrib import admin

from apps.ipd.models import DischargeSummary, IPDAdmission, IPDRoundNote


@admin.register(IPDAdmission)
class IPDAdmissionAdmin(admin.ModelAdmin):
    list_display = (
        "admission_number",
        "patient",
        "attending_doctor",
        "department",
        "ward",
        "bed",
        "admission_type",
        "status",
        "admitted_at",
    )
    list_filter = ("status", "admission_type", "hospital", "ward", "is_active")
    search_fields = (
        "admission_number",
        "patient__mrn",
        "patient__first_name",
        "patient__last_name",
        "attending_doctor__user__last_name",
    )
    ordering = ("-admitted_at",)
    readonly_fields = ("id", "admission_number", "created_at", "updated_at")


@admin.register(IPDRoundNote)
class IPDRoundNoteAdmin(admin.ModelAdmin):
    list_display = ("admission", "doctor", "round_datetime", "clinical_status", "hospital", "is_active")
    list_filter = ("hospital", "is_active", "round_datetime")
    search_fields = ("admission__admission_number", "clinical_status", "observations")
    ordering = ("-round_datetime",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(DischargeSummary)
class DischargeSummaryAdmin(admin.ModelAdmin):
    list_display = (
        "admission",
        "patient",
        "discharge_disposition",
        "prepared_by",
        "discharge_datetime",
        "is_finalized",
        "hospital",
    )
    list_filter = ("discharge_disposition", "is_finalized", "hospital", "is_active")
    search_fields = ("admission__admission_number", "patient__mrn", "final_diagnosis")
    ordering = ("-discharge_datetime",)
    readonly_fields = ("id", "created_at", "updated_at")

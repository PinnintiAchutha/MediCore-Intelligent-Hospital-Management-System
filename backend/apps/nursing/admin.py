"""Django Admin configuration for nursing models."""
from __future__ import annotations

from django.contrib import admin

from apps.nursing.models import MedicationAdministration, NursingCarePlan, NursingShiftHandover


@admin.register(NursingCarePlan)
class NursingCarePlanAdmin(admin.ModelAdmin):
    list_display = ("patient", "admission", "nurse", "status", "hospital", "created_at", "is_active")
    list_filter = ("status", "hospital", "is_active")
    search_fields = ("patient__mrn", "patient__first_name", "care_diagnosis", "nurse__email")
    ordering = ("-created_at",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(MedicationAdministration)
class MedicationAdministrationAdmin(admin.ModelAdmin):
    list_display = (
        "patient",
        "medicine_name",
        "dose",
        "route",
        "scheduled_time",
        "administered_time",
        "status",
        "hospital",
    )
    list_filter = ("status", "route", "hospital", "is_active")
    search_fields = ("medicine_name", "patient__mrn", "patient__first_name")
    ordering = ("-scheduled_time",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(NursingShiftHandover)
class NursingShiftHandoverAdmin(admin.ModelAdmin):
    list_display = (
        "ward",
        "shift_date",
        "shift_type",
        "outgoing_nurse",
        "incoming_nurse",
        "acknowledged_at",
        "hospital",
    )
    list_filter = ("shift_type", "shift_date", "hospital", "is_active")
    search_fields = ("ward__code", "ward__name", "outgoing_nurse__email", "incoming_nurse__email")
    ordering = ("-shift_date", "-created_at")
    readonly_fields = ("id", "created_at", "updated_at")

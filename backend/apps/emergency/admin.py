"""Django Admin configuration for emergency models."""
from __future__ import annotations

from django.contrib import admin

from apps.emergency.models import EmergencyVisit, TriageAssessment


@admin.register(EmergencyVisit)
class EmergencyVisitAdmin(admin.ModelAdmin):
    list_display = (
        "er_number",
        "patient",
        "temporary_name",
        "arrival_mode",
        "arrival_time",
        "assigned_doctor",
        "status",
        "hospital",
    )
    list_filter = ("status", "arrival_mode", "hospital", "is_active")
    search_fields = ("er_number", "temporary_name", "patient__mrn", "patient__first_name", "chief_complaint")
    ordering = ("-arrival_time",)
    readonly_fields = ("id", "er_number", "created_at", "updated_at")


@admin.register(TriageAssessment)
class TriageAssessmentAdmin(admin.ModelAdmin):
    list_display = ("emergency_visit", "esi_level", "pain_score", "triaged_by", "triaged_at", "hospital")
    list_filter = ("esi_level", "hospital", "is_active")
    search_fields = ("emergency_visit__er_number", "red_flags", "triage_notes")
    ordering = ("esi_level", "-triaged_at")
    readonly_fields = ("id", "created_at", "updated_at")

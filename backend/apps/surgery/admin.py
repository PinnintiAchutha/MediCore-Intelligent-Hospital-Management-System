"""Django Admin configuration for surgery models."""
from __future__ import annotations

from django.contrib import admin

from apps.surgery.models import OperationTheatre, SurgerySchedule


@admin.register(OperationTheatre)
class OperationTheatreAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "theatre_type", "floor", "status", "hospital", "is_active")
    list_filter = ("theatre_type", "status", "hospital", "is_active")
    search_fields = ("code", "name", "floor")
    ordering = ("code",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(SurgerySchedule)
class SurgeryScheduleAdmin(admin.ModelAdmin):
    list_display = (
        "surgery_number",
        "procedure_name",
        "patient",
        "lead_surgeon",
        "operation_theatre",
        "scheduled_start",
        "scheduled_end",
        "status",
        "pre_op_checklist_done",
        "hospital",
    )
    list_filter = ("status", "pre_op_checklist_done", "operation_theatre", "hospital", "is_active")
    search_fields = (
        "surgery_number",
        "procedure_name",
        "patient__mrn",
        "patient__first_name",
        "lead_surgeon__user__last_name",
    )
    ordering = ("-scheduled_start",)
    readonly_fields = ("id", "surgery_number", "created_at", "updated_at")

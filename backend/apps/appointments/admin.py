"""Django Admin configuration for appointments models."""
from __future__ import annotations

from django.contrib import admin

from apps.appointments.models import Appointment, AppointmentQueue


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        "appointment_number",
        "patient",
        "doctor",
        "department",
        "scheduled_date",
        "scheduled_time",
        "visit_type",
        "status",
        "hospital",
    )
    list_filter = ("status", "visit_type", "scheduled_date", "hospital", "is_active")
    search_fields = (
        "appointment_number",
        "patient__mrn",
        "patient__first_name",
        "patient__last_name",
        "doctor__user__first_name",
        "doctor__user__last_name",
    )
    ordering = ("-scheduled_date", "scheduled_time")
    readonly_fields = ("id", "appointment_number", "created_at", "updated_at")


@admin.register(AppointmentQueue)
class AppointmentQueueAdmin(admin.ModelAdmin):
    list_display = ("token_number", "appointment", "queue_status", "priority_score", "called_at", "completed_at")
    list_filter = ("queue_status", "hospital", "is_active")
    search_fields = ("appointment__appointment_number", "appointment__patient__mrn")
    ordering = ("-priority_score", "token_number")
    readonly_fields = ("id", "created_at", "updated_at")

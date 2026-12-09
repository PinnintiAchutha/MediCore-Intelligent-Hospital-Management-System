"""Django Admin configuration for doctors models."""
from __future__ import annotations

from django.contrib import admin

from apps.doctors.models import Doctor, DoctorSchedule


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "hospital",
        "department",
        "license_number",
        "specialization",
        "availability_status",
        "consultation_fee",
        "is_active",
    )
    list_filter = ("availability_status", "specialization", "hospital", "department", "is_active")
    search_fields = ("user__email", "user__first_name", "user__last_name", "license_number", "specialization")
    ordering = ("user__first_name", "user__last_name")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(DoctorSchedule)
class DoctorScheduleAdmin(admin.ModelAdmin):
    list_display = (
        "doctor",
        "day_of_week",
        "start_time",
        "end_time",
        "slot_duration_minutes",
        "room_number",
        "is_active",
    )
    list_filter = ("day_of_week", "hospital", "is_active")
    search_fields = ("doctor__user__first_name", "doctor__user__last_name", "doctor__license_number", "room_number")
    ordering = ("day_of_week", "start_time")
    readonly_fields = ("id", "created_at", "updated_at")

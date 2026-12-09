"""Django Admin configuration for hospitals models."""
from __future__ import annotations

from django.contrib import admin

from apps.hospitals.models import Department, Hospital, SystemConfiguration


@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "name",
        "hospital_type",
        "city",
        "state",
        "bed_capacity",
        "icu_capacity",
        "emergency_24x7",
        "is_active",
    )
    list_filter = ("hospital_type", "emergency_24x7", "country", "state", "is_active")
    search_fields = ("code", "name", "license_number", "city", "email")
    ordering = ("name",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "hospital", "department_type", "head_name", "floor", "is_active")
    list_filter = ("department_type", "hospital", "is_active")
    search_fields = ("code", "name", "head_name", "hospital__code", "hospital__name")
    ordering = ("hospital", "name")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(SystemConfiguration)
class SystemConfigurationAdmin(admin.ModelAdmin):
    list_display = ("key", "hospital", "category", "is_sensitive", "is_active", "updated_at")
    list_filter = ("category", "is_sensitive", "hospital", "is_active")
    search_fields = ("key", "description", "hospital__code")
    ordering = ("category", "key")
    readonly_fields = ("id", "created_at", "updated_at")

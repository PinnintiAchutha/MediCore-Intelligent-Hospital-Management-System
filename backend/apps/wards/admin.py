"""Django Admin configuration for wards models."""
from __future__ import annotations

from django.contrib import admin

from apps.wards.models import Bed, BedAllocation, Ward


@admin.register(Ward)
class WardAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "hospital", "department", "ward_type", "floor", "total_beds", "gender_policy", "is_active")
    list_filter = ("ward_type", "gender_policy", "hospital", "is_active")
    search_fields = ("code", "name", "floor", "hospital__code")
    ordering = ("hospital", "name")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(Bed)
class BedAdmin(admin.ModelAdmin):
    list_display = ("bed_number", "ward", "bed_type", "status", "daily_rate", "hospital", "is_active")
    list_filter = ("status", "bed_type", "hospital", "ward", "is_active")
    search_fields = ("bed_number", "ward__code", "ward__name")
    ordering = ("ward__name", "bed_number")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(BedAllocation)
class BedAllocationAdmin(admin.ModelAdmin):
    list_display = ("bed", "patient", "admission", "allocated_by", "allocated_at", "released_at", "is_current")
    list_filter = ("is_current", "hospital", "is_active")
    search_fields = ("bed__bed_number", "patient__mrn", "patient__first_name", "admission__admission_number")
    ordering = ("-allocated_at",)
    readonly_fields = ("id", "created_at", "updated_at")

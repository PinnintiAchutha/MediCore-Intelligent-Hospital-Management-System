"""Django Admin configuration for analytics models."""
from __future__ import annotations

from django.contrib import admin

from apps.analytics.models import AIForecastRun, ReportSnapshot


@admin.register(ReportSnapshot)
class ReportSnapshotAdmin(admin.ModelAdmin):
    list_display = ("title", "report_type", "hospital", "generated_by", "generated_at", "is_active")
    list_filter = ("report_type", "hospital", "is_active")
    search_fields = ("title", "hospital__code", "hospital__name", "generated_by__email")
    ordering = ("-generated_at",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(AIForecastRun)
class AIForecastRunAdmin(admin.ModelAdmin):
    list_display = ("model_name", "hospital", "created_by", "is_active", "created_at")
    list_filter = ("model_name", "hospital", "is_active")
    search_fields = ("model_name", "hospital__code", "created_by__email")
    ordering = ("-created_at",)
    readonly_fields = ("id", "created_at", "updated_at")

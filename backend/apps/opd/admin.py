"""Django Admin configuration for opd models."""
from __future__ import annotations

from django.contrib import admin

from apps.opd.models import OPDVisit


@admin.register(OPDVisit)
class OPDVisitAdmin(admin.ModelAdmin):
    list_display = (
        "visit_number",
        "patient",
        "doctor",
        "department",
        "status",
        "follow_up_date",
        "hospital",
        "created_at",
    )
    list_filter = ("status", "hospital", "department", "is_active")
    search_fields = (
        "visit_number",
        "patient__mrn",
        "patient__first_name",
        "patient__last_name",
        "doctor__user__last_name",
    )
    ordering = ("-created_at",)
    readonly_fields = ("id", "visit_number", "created_at", "updated_at")

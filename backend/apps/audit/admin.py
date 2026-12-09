"""Django Admin configuration for audit models."""
from __future__ import annotations

from django.contrib import admin

from apps.audit.models import AuditLog, SecurityAlert


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "actor", "action", "resource_type", "resource_id", "method", "status_code", "hospital")
    list_filter = ("action", "resource_type", "method", "status_code", "hospital", "is_active")
    search_fields = ("action", "resource_type", "resource_id", "path", "ip_address", "actor__email")
    ordering = ("-timestamp",)
    readonly_fields = ("id", "created_at", "updated_at", "timestamp")


@admin.register(SecurityAlert)
class SecurityAlertAdmin(admin.ModelAdmin):
    list_display = (
        "alert_type",
        "severity",
        "user",
        "source_ip",
        "is_resolved",
        "resolved_by",
        "detected_at",
        "hospital",
    )
    list_filter = ("severity", "is_resolved", "alert_type", "hospital", "is_active")
    search_fields = ("alert_type", "description", "source_ip", "user__email")
    ordering = ("-detected_at",)
    readonly_fields = ("id", "created_at", "updated_at", "detected_at")

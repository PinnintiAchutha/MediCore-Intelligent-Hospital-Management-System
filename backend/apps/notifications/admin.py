"""Django Admin configuration for notifications models."""
from __future__ import annotations

from django.contrib import admin

from apps.notifications.models import Notification, NotificationTemplate


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "recipient", "category", "priority", "is_read", "read_at", "hospital", "created_at")
    list_filter = ("category", "priority", "is_read", "hospital", "is_active")
    search_fields = ("title", "message", "recipient__email", "recipient__first_name")
    ordering = ("-created_at",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    list_display = ("code", "channel", "subject_template", "hospital", "is_active", "updated_at")
    list_filter = ("channel", "hospital", "is_active")
    search_fields = ("code", "subject_template", "body_template")
    ordering = ("code", "channel")
    readonly_fields = ("id", "created_at", "updated_at")

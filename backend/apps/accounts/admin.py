"""Django Admin configuration for accounts models."""
from __future__ import annotations

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from apps.accounts.models import RolePermissionPolicy, User, UserSession


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        "email",
        "first_name",
        "last_name",
        "role",
        "hospital",
        "mfa_enabled",
        "is_active",
        "is_staff",
    )
    list_filter = ("role", "is_active", "is_staff", "mfa_enabled", "hospital")
    search_fields = ("email", "username", "first_name", "last_name", "employee_id", "phone")
    ordering = ("email",)
    readonly_fields = ("id", "last_login", "date_joined", "password_changed_at")
    fieldsets = (
        (None, {"fields": ("id", "email", "username", "password")}),
        ("Personal Info", {"fields": ("first_name", "last_name", "phone", "employee_id")}),
        ("Tenancy & Role", {"fields": ("role", "hospital")}),
        ("Security & MFA", {"fields": ("mfa_enabled", "failed_login_attempts", "locked_until", "password_changed_at")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Important Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "first_name", "last_name", "role", "hospital", "password1", "password2"),
            },
        ),
    )


@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    list_display = ("user", "jti", "ip_address", "last_activity_at", "revoked_at", "is_active")
    list_filter = ("is_active", "revoked_at", "created_at")
    search_fields = ("user__email", "jti", "ip_address", "user_agent")
    ordering = ("-last_activity_at",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(RolePermissionPolicy)
class RolePermissionPolicyAdmin(admin.ModelAdmin):
    list_display = ("role", "module_name", "can_view", "can_create", "can_update", "can_delete", "is_active")
    list_filter = ("role", "can_view", "can_create", "can_update", "can_delete", "is_active")
    search_fields = ("role", "module_name")
    ordering = ("role", "module_name")
    readonly_fields = ("id", "created_at", "updated_at")

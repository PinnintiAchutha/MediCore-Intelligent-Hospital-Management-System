"""Django Admin configuration for patients models."""
from __future__ import annotations

from django.contrib import admin

from apps.patients.models import Patient, PatientDocument


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = (
        "mrn",
        "first_name",
        "last_name",
        "hospital",
        "gender",
        "blood_group",
        "phone",
        "city",
        "is_active",
    )
    list_filter = ("gender", "blood_group", "hospital", "is_active")
    search_fields = ("mrn", "first_name", "last_name", "phone", "email", "insurance_member_id")
    ordering = ("-created_at",)
    readonly_fields = ("id", "mrn", "created_at", "updated_at")


@admin.register(PatientDocument)
class PatientDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "patient", "document_type", "hospital", "uploaded_by", "is_active", "created_at")
    list_filter = ("document_type", "hospital", "is_active")
    search_fields = ("title", "patient__mrn", "patient__first_name", "patient__last_name", "ai_classified_category")
    ordering = ("-created_at",)
    readonly_fields = ("id", "created_at", "updated_at")

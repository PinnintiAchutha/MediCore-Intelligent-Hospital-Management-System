"""Django Admin configuration for emr models."""
from __future__ import annotations

from django.contrib import admin

from apps.emr.models import Allergy, ClinicalNote, Diagnosis, MedicalRecord, VitalSign


@admin.register(MedicalRecord)
class MedicalRecordAdmin(admin.ModelAdmin):
    list_display = ("record_number", "patient", "hospital", "created_by", "is_active", "created_at")
    list_filter = ("hospital", "is_active")
    search_fields = ("record_number", "patient__mrn", "patient__first_name", "patient__last_name")
    ordering = ("-created_at",)
    readonly_fields = ("id", "record_number", "created_at", "updated_at")


@admin.register(VitalSign)
class VitalSignAdmin(admin.ModelAdmin):
    list_display = (
        "patient",
        "hospital",
        "temperature_c",
        "heart_rate_bpm",
        "systolic_bp",
        "diastolic_bp",
        "spo2_pct",
        "is_abnormal",
        "recorded_at",
    )
    list_filter = ("is_abnormal", "hospital", "is_active", "recorded_at")
    search_fields = ("patient__mrn", "patient__first_name", "patient__last_name")
    ordering = ("-recorded_at",)
    readonly_fields = ("id", "bmi", "is_abnormal", "created_at", "updated_at")


@admin.register(Allergy)
class AllergyAdmin(admin.ModelAdmin):
    list_display = ("patient", "allergen", "allergy_type", "severity", "status", "hospital", "is_active")
    list_filter = ("allergy_type", "severity", "status", "hospital", "is_active")
    search_fields = ("allergen", "patient__mrn", "patient__first_name", "patient__last_name")
    ordering = ("-created_at",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(Diagnosis)
class DiagnosisAdmin(admin.ModelAdmin):
    list_display = (
        "patient",
        "icd10_code",
        "description",
        "diagnosis_type",
        "status",
        "doctor",
        "diagnosed_at",
    )
    list_filter = ("diagnosis_type", "status", "hospital", "is_active")
    search_fields = ("icd10_code", "description", "patient__mrn", "patient__first_name", "patient__last_name")
    ordering = ("-diagnosed_at",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(ClinicalNote)
class ClinicalNoteAdmin(admin.ModelAdmin):
    list_display = ("patient", "note_type", "author", "encounter_ref", "is_signed", "signed_at", "hospital")
    list_filter = ("note_type", "is_signed", "hospital", "is_active")
    search_fields = ("patient__mrn", "patient__first_name", "patient__last_name", "encounter_ref")
    ordering = ("-created_at",)
    readonly_fields = ("id", "created_at", "updated_at")

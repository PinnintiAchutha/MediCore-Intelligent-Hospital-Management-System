"""Serializers for EMR models: MedicalRecord, VitalSign, Allergy, Diagnosis, ClinicalNote."""
from __future__ import annotations

from common.permissions import ROLE_SUPER_ADMIN
from rest_framework import serializers

from apps.emr.models import Allergy, ClinicalNote, Diagnosis, MedicalRecord, VitalSign
from apps.patients.models import Patient


def _format_user_name(user) -> str:
    if not user:
        return ""
    return user.get_full_name() or user.email


class PatientTenantValidationMixin:
    """Ensure referenced patient belongs to the caller's hospital."""

    def validate_patient(self, patient: Patient) -> Patient:
        request = self.context.get("request")
        if request and getattr(request, "user", None) and request.user.is_authenticated:
            user = request.user
            if not (user.is_superuser or user.role == ROLE_SUPER_ADMIN):
                if user.hospital_id and patient.hospital_id != user.hospital_id:
                    raise serializers.ValidationError("Patient belongs to a different hospital.")
        return patient


class MedicalRecordSerializer(PatientTenantValidationMixin, serializers.ModelSerializer):
    """Serializer for master longitudinal MedicalRecord."""

    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_mrn = serializers.CharField(source="patient.mrn", read_only=True)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = MedicalRecord
        fields = [
            "id",
            "hospital",
            "patient",
            "patient_name",
            "patient_mrn",
            "record_number",
            "primary_complaint",
            "summary",
            "past_medical_history",
            "family_history",
            "social_history",
            "created_by",
            "created_by_name",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "record_number", "created_by", "created_at", "updated_at"]

    def get_created_by_name(self, obj: MedicalRecord) -> str:
        return _format_user_name(obj.created_by)


class VitalSignSerializer(PatientTenantValidationMixin, serializers.ModelSerializer):
    """Serializer for VitalSign observations with range validation."""

    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_mrn = serializers.CharField(source="patient.mrn", read_only=True)
    recorded_by_name = serializers.SerializerMethodField()

    class Meta:
        model = VitalSign
        fields = [
            "id",
            "hospital",
            "patient",
            "patient_name",
            "patient_mrn",
            "recorded_by",
            "recorded_by_name",
            "temperature_c",
            "heart_rate_bpm",
            "systolic_bp",
            "diastolic_bp",
            "respiratory_rate",
            "spo2_pct",
            "weight_kg",
            "height_cm",
            "bmi",
            "pain_score",
            "recorded_at",
            "is_abnormal",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "recorded_by", "bmi", "is_abnormal", "created_at", "updated_at"]

    def get_recorded_by_name(self, obj: VitalSign) -> str:
        return _format_user_name(obj.recorded_by)

    def validate_pain_score(self, value):
        if value is not None and not (0 <= value <= 10):
            raise serializers.ValidationError("Pain score must be between 0 and 10.")
        return value

    def validate_spo2_pct(self, value):
        if value is not None and not (0 <= value <= 100):
            raise serializers.ValidationError("SpO2 percentage must be between 0 and 100.")
        return value

    def validate_weight_kg(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Weight must be greater than zero.")
        return value

    def validate_height_cm(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Height must be greater than zero.")
        return value


class AllergySerializer(PatientTenantValidationMixin, serializers.ModelSerializer):
    """Serializer for patient Allergy records."""

    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_mrn = serializers.CharField(source="patient.mrn", read_only=True)
    verified_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Allergy
        fields = [
            "id",
            "hospital",
            "patient",
            "patient_name",
            "patient_mrn",
            "allergen",
            "allergy_type",
            "reaction",
            "severity",
            "verified_by",
            "verified_by_name",
            "onset_date",
            "status",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "verified_by", "created_at", "updated_at"]

    def get_verified_by_name(self, obj: Allergy) -> str:
        return _format_user_name(obj.verified_by)


class DiagnosisSerializer(PatientTenantValidationMixin, serializers.ModelSerializer):
    """Serializer for ICD-10 coded Diagnosis records."""

    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_mrn = serializers.CharField(source="patient.mrn", read_only=True)
    doctor_name = serializers.SerializerMethodField()

    class Meta:
        model = Diagnosis
        fields = [
            "id",
            "hospital",
            "patient",
            "patient_name",
            "patient_mrn",
            "doctor",
            "doctor_name",
            "icd10_code",
            "description",
            "diagnosis_type",
            "status",
            "diagnosed_at",
            "notes",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]

    def get_doctor_name(self, obj: Diagnosis) -> str:
        return _format_user_name(obj.doctor)


class ClinicalNoteSerializer(PatientTenantValidationMixin, serializers.ModelSerializer):
    """Serializer for ClinicalNote records with read-only signature metadata."""

    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_mrn = serializers.CharField(source="patient.mrn", read_only=True)
    author_name = serializers.SerializerMethodField()

    class Meta:
        model = ClinicalNote
        fields = [
            "id",
            "hospital",
            "patient",
            "patient_name",
            "patient_mrn",
            "author",
            "author_name",
            "note_type",
            "subjective",
            "objective",
            "assessment",
            "plan",
            "encounter_ref",
            "is_signed",
            "signed_at",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "author", "is_signed", "signed_at", "created_at", "updated_at"]

    def get_author_name(self, obj: ClinicalNote) -> str:
        return _format_user_name(obj.author)

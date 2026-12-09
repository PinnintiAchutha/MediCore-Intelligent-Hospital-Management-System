"""Serializers for EmergencyVisit and TriageAssessment APIs."""
from __future__ import annotations

from rest_framework import serializers

from apps.emergency.models import EmergencyVisit, TriageAssessment


class TriageAssessmentSerializer(serializers.ModelSerializer):
    er_number = serializers.CharField(source="emergency_visit.er_number", read_only=True)
    triaged_by_name = serializers.SerializerMethodField()
    esi_display = serializers.CharField(source="get_esi_level_display", read_only=True)

    class Meta:
        model = TriageAssessment
        fields = [
            "id",
            "hospital",
            "emergency_visit",
            "er_number",
            "triaged_by",
            "triaged_by_name",
            "esi_level",
            "esi_display",
            "pain_score",
            "vital_snapshot_json",
            "red_flags",
            "triage_notes",
            "triaged_at",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]
        extra_kwargs = {
            "triaged_by": {"required": False},
        }

    def get_triaged_by_name(self, obj: TriageAssessment) -> str:
        user = getattr(obj, "triaged_by", None)
        if not user:
            return ""
        return user.get_full_name() or user.email


class EmergencyVisitSerializer(serializers.ModelSerializer):
    patient_display_name = serializers.SerializerMethodField()
    assigned_doctor_name = serializers.SerializerMethodField()
    triage_assessments = TriageAssessmentSerializer(many=True, read_only=True)

    class Meta:
        model = EmergencyVisit
        fields = [
            "id",
            "hospital",
            "er_number",
            "patient",
            "temporary_name",
            "patient_display_name",
            "arrival_mode",
            "arrival_time",
            "chief_complaint",
            "assigned_doctor",
            "assigned_doctor_name",
            "status",
            "disposition",
            "disposition_time",
            "triage_assessments",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "er_number", "created_at", "updated_at"]

    def get_patient_display_name(self, obj: EmergencyVisit) -> str:
        patient = getattr(obj, "patient", None)
        if patient:
            if getattr(patient, "full_name", None):
                return patient.full_name
            first = getattr(patient, "first_name", "") or ""
            last = getattr(patient, "last_name", "") or ""
            full = f"{first} {last}".strip()
            if full:
                return full
            user = getattr(patient, "user", None)
            return (user.get_full_name() or user.email) if user else str(patient)
        return obj.temporary_name or "Unidentified Patient"

    def get_assigned_doctor_name(self, obj: EmergencyVisit) -> str | None:
        doctor = getattr(obj, "assigned_doctor", None)
        if not doctor:
            return None
        return doctor.user.get_full_name() or doctor.user.email

    def validate(self, attrs):
        patient = attrs.get("patient", getattr(self.instance, "patient", None))
        temporary_name = attrs.get(
            "temporary_name", getattr(self.instance, "temporary_name", "")
        )
        if not patient and not (temporary_name or "").strip():
            raise serializers.ValidationError(
                "Either 'patient' or 'temporary_name' must be provided for an emergency visit."
            )
        return attrs

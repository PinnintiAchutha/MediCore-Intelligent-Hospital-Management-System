"""Serializers for OPDVisit APIs."""
from __future__ import annotations

from rest_framework import serializers

from apps.opd.models import OPDVisit


class OPDVisitSerializer(serializers.ModelSerializer):
    patient_name = serializers.SerializerMethodField()
    doctor_name = serializers.SerializerMethodField()
    department_name = serializers.CharField(source="department.name", read_only=True)
    appointment_number = serializers.CharField(
        source="appointment.appointment_number", read_only=True, allow_null=True
    )

    class Meta:
        model = OPDVisit
        fields = [
            "id",
            "hospital",
            "visit_number",
            "patient",
            "patient_name",
            "doctor",
            "doctor_name",
            "department",
            "department_name",
            "appointment",
            "appointment_number",
            "chief_complaint",
            "symptoms",
            "clinical_findings",
            "treatment_plan",
            "follow_up_date",
            "status",
            "consultation_started_at",
            "consultation_ended_at",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "visit_number",
            "consultation_started_at",
            "consultation_ended_at",
            "created_at",
            "updated_at",
        ]

    def get_patient_name(self, obj: OPDVisit) -> str:
        patient = getattr(obj, "patient", None)
        if not patient:
            return ""
        if getattr(patient, "full_name", None):
            return patient.full_name
        first = getattr(patient, "first_name", "") or ""
        last = getattr(patient, "last_name", "") or ""
        full = f"{first} {last}".strip()
        if full:
            return full
        user = getattr(patient, "user", None)
        return (user.get_full_name() or user.email) if user else str(patient)

    def get_doctor_name(self, obj: OPDVisit) -> str:
        doctor = getattr(obj, "doctor", None)
        if not doctor:
            return ""
        return doctor.user.get_full_name() or doctor.user.email

"""Serializers for Appointment and AppointmentQueue APIs."""
from __future__ import annotations

from rest_framework import serializers

from apps.appointments.models import Appointment, AppointmentQueue


class AppointmentQueueSerializer(serializers.ModelSerializer):
    appointment_number = serializers.CharField(
        source="appointment.appointment_number", read_only=True
    )
    patient_id = serializers.UUIDField(source="appointment.patient_id", read_only=True)
    doctor_id = serializers.UUIDField(source="appointment.doctor_id", read_only=True)

    class Meta:
        model = AppointmentQueue
        fields = [
            "id",
            "hospital",
            "appointment",
            "appointment_number",
            "patient_id",
            "doctor_id",
            "token_number",
            "queue_status",
            "priority_score",
            "called_at",
            "completed_at",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]


class AppointmentSerializer(serializers.ModelSerializer):
    patient_name = serializers.SerializerMethodField()
    doctor_name = serializers.SerializerMethodField()
    department_name = serializers.CharField(source="department.name", read_only=True)
    queue_entry = AppointmentQueueSerializer(read_only=True)

    class Meta:
        model = Appointment
        fields = [
            "id",
            "hospital",
            "appointment_number",
            "patient",
            "patient_name",
            "doctor",
            "doctor_name",
            "department",
            "department_name",
            "scheduled_date",
            "scheduled_time",
            "duration_minutes",
            "visit_type",
            "status",
            "reason",
            "noshow_risk_score",
            "checked_in_at",
            "cancelled_reason",
            "queue_entry",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "appointment_number",
            "checked_in_at",
            "created_at",
            "updated_at",
        ]

    def get_patient_name(self, obj: Appointment) -> str:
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

    def get_doctor_name(self, obj: Appointment) -> str:
        doctor = getattr(obj, "doctor", None)
        if not doctor:
            return ""
        return doctor.user.get_full_name() or doctor.user.email

    def validate(self, attrs):
        doctor = attrs.get("doctor", getattr(self.instance, "doctor", None))
        scheduled_date = attrs.get(
            "scheduled_date", getattr(self.instance, "scheduled_date", None)
        )
        scheduled_time = attrs.get(
            "scheduled_time", getattr(self.instance, "scheduled_time", None)
        )
        status_val = attrs.get("status", getattr(self.instance, "status", "SCHEDULED"))

        if doctor and scheduled_date and scheduled_time and status_val != "CANCELLED":
            conflict_qs = Appointment.objects.filter(
                doctor=doctor,
                scheduled_date=scheduled_date,
                scheduled_time=scheduled_time,
                is_active=True,
            ).exclude(status="CANCELLED")
            if self.instance is not None:
                conflict_qs = conflict_qs.exclude(pk=self.instance.pk)
            if conflict_qs.exists():
                raise serializers.ValidationError(
                    {
                        "non_field_errors": [
                            "Double-booking conflict: this doctor already has a non-cancelled appointment at the selected date and time."
                        ]
                    }
                )
        return attrs

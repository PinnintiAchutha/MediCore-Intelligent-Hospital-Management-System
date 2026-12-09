"""Serializers for Doctor and DoctorSchedule APIs."""
from __future__ import annotations

from rest_framework import serializers

from apps.doctors.models import Doctor, DoctorSchedule


class DoctorScheduleSerializer(serializers.ModelSerializer):
    doctor_name = serializers.SerializerMethodField()
    day_name = serializers.CharField(source="get_day_of_week_display", read_only=True)

    class Meta:
        model = DoctorSchedule
        fields = [
            "id",
            "hospital",
            "doctor",
            "doctor_name",
            "day_of_week",
            "day_name",
            "start_time",
            "end_time",
            "slot_duration_minutes",
            "room_number",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]

    def get_doctor_name(self, obj: DoctorSchedule) -> str:
        user = obj.doctor.user
        return user.get_full_name() or user.email

    def validate(self, attrs):
        start_time = attrs.get("start_time", getattr(self.instance, "start_time", None))
        end_time = attrs.get("end_time", getattr(self.instance, "end_time", None))
        if start_time and end_time and end_time <= start_time:
            raise serializers.ValidationError({"end_time": "end_time must be after start_time."})
        return attrs


class DoctorSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    email = serializers.EmailField(source="user.email", read_only=True)
    phone = serializers.CharField(source="user.phone", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)
    schedules = DoctorScheduleSerializer(many=True, read_only=True)

    class Meta:
        model = Doctor
        fields = [
            "id",
            "hospital",
            "hospital_name",
            "user",
            "full_name",
            "email",
            "phone",
            "department",
            "department_name",
            "license_number",
            "specialization",
            "qualification",
            "consultation_fee",
            "experience_years",
            "availability_status",
            "max_daily_appointments",
            "bio",
            "schedules",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]

    def get_full_name(self, obj: Doctor) -> str:
        return obj.user.get_full_name() or obj.user.email

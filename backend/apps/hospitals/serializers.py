"""Serializers for Hospitals, Departments, and System Configurations."""
from __future__ import annotations

from rest_framework import serializers

from apps.hospitals.models import Department, Hospital, SystemConfiguration


class HospitalSerializer(serializers.ModelSerializer):
    department_count = serializers.IntegerField(source="hospitals_department_records.count", read_only=True)

    class Meta:
        model = Hospital
        fields = [
            "id",
            "code",
            "name",
            "license_number",
            "hospital_type",
            "address",
            "city",
            "state",
            "country",
            "postal_code",
            "phone",
            "email",
            "website",
            "bed_capacity",
            "icu_capacity",
            "emergency_24x7",
            "accreditation",
            "timezone",
            "department_count",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class DepartmentSerializer(serializers.ModelSerializer):
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)

    class Meta:
        model = Department
        fields = [
            "id",
            "hospital",
            "hospital_name",
            "code",
            "name",
            "department_type",
            "head_name",
            "floor",
            "phone_extension",
            "annual_budget",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]


class SystemConfigurationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemConfiguration
        fields = [
            "id",
            "hospital",
            "key",
            "value_json",
            "category",
            "is_sensitive",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.is_sensitive:
            data["value_json"] = {"redacted": True}
        return data

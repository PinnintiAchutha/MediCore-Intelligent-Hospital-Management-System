"""Serializers for Nursing Care Plans, MAR, and Shift Handovers."""
from __future__ import annotations

from rest_framework import serializers

from apps.nursing.models import (
    MedicationAdministration,
    NursingCarePlan,
    NursingShiftHandover,
)


def _format_user_name(user) -> str:
    if not user:
        return ""
    return user.get_full_name() or user.email


class NursingCarePlanSerializer(serializers.ModelSerializer):
    patient_name = serializers.SerializerMethodField()
    nurse_name = serializers.SerializerMethodField()

    class Meta:
        model = NursingCarePlan
        fields = [
            "id",
            "hospital",
            "patient",
            "patient_name",
            "admission",
            "nurse",
            "nurse_name",
            "care_diagnosis",
            "goals",
            "interventions",
            "status",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]
        extra_kwargs = {
            "nurse": {"required": False},
        }

    def get_patient_name(self, obj: NursingCarePlan) -> str:
        return str(obj.patient) if obj.patient_id else ""

    def get_nurse_name(self, obj: NursingCarePlan) -> str:
        return _format_user_name(obj.nurse) if obj.nurse_id else ""


class MedicationAdministrationSerializer(serializers.ModelSerializer):
    patient_name = serializers.SerializerMethodField()
    administered_by_name = serializers.SerializerMethodField()

    class Meta:
        model = MedicationAdministration
        fields = [
            "id",
            "hospital",
            "patient",
            "patient_name",
            "admission",
            "prescription_item",
            "medicine_name",
            "dose",
            "route",
            "scheduled_time",
            "administered_time",
            "administered_by",
            "administered_by_name",
            "status",
            "notes",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "administered_time",
            "administered_by",
            "created_at",
            "updated_at",
        ]

    def get_patient_name(self, obj: MedicationAdministration) -> str:
        return str(obj.patient) if obj.patient_id else ""

    def get_administered_by_name(self, obj: MedicationAdministration) -> str:
        return _format_user_name(obj.administered_by) if obj.administered_by_id else ""


class MedicationActionSerializer(serializers.Serializer):
    """Optional payload when administering or holding a scheduled dose."""

    administered_time = serializers.DateTimeField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class NursingShiftHandoverSerializer(serializers.ModelSerializer):
    ward_code = serializers.CharField(source="ward.code", read_only=True)
    ward_name = serializers.CharField(source="ward.name", read_only=True)
    outgoing_nurse_name = serializers.SerializerMethodField()
    incoming_nurse_name = serializers.SerializerMethodField()

    class Meta:
        model = NursingShiftHandover
        fields = [
            "id",
            "hospital",
            "ward",
            "ward_code",
            "ward_name",
            "outgoing_nurse",
            "outgoing_nurse_name",
            "incoming_nurse",
            "incoming_nurse_name",
            "shift_date",
            "shift_type",
            "patient_summary_json",
            "critical_alerts",
            "acknowledged_at",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "acknowledged_at", "created_at", "updated_at"]
        extra_kwargs = {
            "outgoing_nurse": {"required": False},
        }

    def get_outgoing_nurse_name(self, obj: NursingShiftHandover) -> str:
        return _format_user_name(obj.outgoing_nurse) if obj.outgoing_nurse_id else ""

    def get_incoming_nurse_name(self, obj: NursingShiftHandover) -> str:
        return _format_user_name(obj.incoming_nurse) if obj.incoming_nurse_id else ""

    def validate_ward(self, ward):
        request = self.context.get("request")
        if request and request.user.is_authenticated and request.user.hospital_id:
            if not (request.user.is_superuser or request.user.role == "super_admin"):
                if ward.hospital_id != request.user.hospital_id:
                    raise serializers.ValidationError("Ward does not belong to your hospital.")
        return ward

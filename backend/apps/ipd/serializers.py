"""Serializers for IPDAdmission, IPDRoundNote, and DischargeSummary APIs."""
from __future__ import annotations

from rest_framework import serializers

from apps.ipd.models import DischargeSummary, IPDAdmission, IPDRoundNote


def _resolve_patient_name(patient) -> str:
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


class IPDRoundNoteSerializer(serializers.ModelSerializer):
    doctor_name = serializers.SerializerMethodField()
    admission_number = serializers.CharField(
        source="admission.admission_number", read_only=True
    )

    class Meta:
        model = IPDRoundNote
        fields = [
            "id",
            "hospital",
            "admission",
            "admission_number",
            "doctor",
            "doctor_name",
            "round_datetime",
            "clinical_status",
            "observations",
            "orders_summary",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]

    def get_doctor_name(self, obj: IPDRoundNote) -> str:
        return obj.doctor.user.get_full_name() or obj.doctor.user.email


class IPDAdmissionSerializer(serializers.ModelSerializer):
    patient_name = serializers.SerializerMethodField()
    attending_doctor_name = serializers.SerializerMethodField()
    department_name = serializers.CharField(source="department.name", read_only=True)
    ward_name = serializers.SerializerMethodField()
    bed_label = serializers.SerializerMethodField()
    round_notes = IPDRoundNoteSerializer(many=True, read_only=True)

    class Meta:
        model = IPDAdmission
        fields = [
            "id",
            "hospital",
            "admission_number",
            "patient",
            "patient_name",
            "attending_doctor",
            "attending_doctor_name",
            "department",
            "department_name",
            "ward",
            "ward_name",
            "bed",
            "bed_label",
            "admission_type",
            "admission_reason",
            "admitted_at",
            "expected_discharge_at",
            "actual_discharge_at",
            "status",
            "round_notes",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "admission_number",
            "actual_discharge_at",
            "created_at",
            "updated_at",
        ]

    def get_patient_name(self, obj: IPDAdmission) -> str:
        return _resolve_patient_name(getattr(obj, "patient", None))

    def get_attending_doctor_name(self, obj: IPDAdmission) -> str:
        doctor = getattr(obj, "attending_doctor", None)
        if not doctor:
            return ""
        return doctor.user.get_full_name() or doctor.user.email

    def get_ward_name(self, obj: IPDAdmission) -> str | None:
        ward = getattr(obj, "ward", None)
        if not ward:
            return None
        return getattr(ward, "name", None) or str(ward)

    def get_bed_label(self, obj: IPDAdmission) -> str | None:
        bed = getattr(obj, "bed", None)
        if not bed:
            return None
        return getattr(bed, "bed_number", None) or getattr(bed, "code", None) or str(bed)


class DischargeSummarySerializer(serializers.ModelSerializer):
    admission_number = serializers.CharField(
        source="admission.admission_number", read_only=True
    )
    patient_name = serializers.SerializerMethodField()
    prepared_by_name = serializers.SerializerMethodField()

    class Meta:
        model = DischargeSummary
        fields = [
            "id",
            "hospital",
            "admission",
            "admission_number",
            "patient",
            "patient_name",
            "prepared_by",
            "prepared_by_name",
            "discharge_disposition",
            "final_diagnosis",
            "hospital_course",
            "discharge_medications_summary",
            "follow_up_instructions",
            "discharge_datetime",
            "is_finalized",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "is_finalized",
            "created_at",
            "updated_at",
        ]
        extra_kwargs = {
            "patient": {"required": False},
            "prepared_by": {"required": False},
        }

    def get_patient_name(self, obj: DischargeSummary) -> str:
        return _resolve_patient_name(getattr(obj, "patient", None))

    def get_prepared_by_name(self, obj: DischargeSummary) -> str:
        user = getattr(obj, "prepared_by", None)
        if not user:
            return ""
        return user.get_full_name() or user.email

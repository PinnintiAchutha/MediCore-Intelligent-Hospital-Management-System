"""Serializers for Radiology orders, imaging records, and workflow actions."""
from __future__ import annotations

from common.validators import validate_uploaded_file
from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.radiology.models import ImagingRecord, RadiologyOrder

User = get_user_model()


def _display_name(obj, fallback: str = "") -> str:
    if obj is None:
        return fallback
    full_name = getattr(obj, "full_name", None)
    if full_name:
        return str(full_name)
    get_full_name = getattr(obj, "get_full_name", None)
    if callable(get_full_name):
        name = get_full_name()
        if name:
            return name
    first = getattr(obj, "first_name", "")
    last = getattr(obj, "last_name", "")
    combined = f"{first} {last}".strip()
    if combined:
        return combined
    return str(obj)


class ImagingRecordSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="radiology_order.order_number", read_only=True)
    modality = serializers.CharField(source="radiology_order.modality", read_only=True)
    body_part = serializers.CharField(source="radiology_order.body_part", read_only=True)
    performed_by_name = serializers.SerializerMethodField()
    radiologist_name = serializers.SerializerMethodField()

    class Meta:
        model = ImagingRecord
        fields = [
            "id",
            "hospital",
            "radiology_order",
            "order_number",
            "modality",
            "body_part",
            "performed_by",
            "performed_by_name",
            "radiologist",
            "radiologist_name",
            "study_uid",
            "findings",
            "impression",
            "image_file",
            "report_generated_at",
            "is_critical",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "study_uid",
            "report_generated_at",
            "created_at",
            "updated_at",
        ]

    def get_performed_by_name(self, obj: ImagingRecord) -> str:
        return _display_name(obj.performed_by)

    def get_radiologist_name(self, obj: ImagingRecord) -> str:
        return _display_name(obj.radiologist)


class RadiologyOrderSerializer(serializers.ModelSerializer):
    patient_name = serializers.SerializerMethodField()
    patient_mrn = serializers.SerializerMethodField()
    ordered_by_name = serializers.SerializerMethodField()
    imaging_record = ImagingRecordSerializer(read_only=True)

    class Meta:
        model = RadiologyOrder
        fields = [
            "id",
            "hospital",
            "order_number",
            "patient",
            "patient_name",
            "patient_mrn",
            "ordered_by",
            "ordered_by_name",
            "modality",
            "body_part",
            "clinical_indication",
            "priority",
            "status",
            "scheduled_at",
            "imaging_record",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "order_number",
            "status",
            "created_at",
            "updated_at",
        ]
        extra_kwargs = {
            "ordered_by": {"required": False},
        }

    def get_patient_name(self, obj: RadiologyOrder) -> str:
        return _display_name(obj.patient)

    def get_patient_mrn(self, obj: RadiologyOrder) -> str:
        return (
            getattr(obj.patient, "mrn", None)
            or getattr(obj.patient, "medical_record_number", None)
            or str(obj.patient_id)
        )

    def get_ordered_by_name(self, obj: RadiologyOrder) -> str:
        return _display_name(obj.ordered_by)


class ScheduleRadiologySerializer(serializers.Serializer):
    scheduled_at = serializers.DateTimeField()


class CompleteImagingSerializer(serializers.Serializer):
    performed_by = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), required=False, allow_null=True
    )
    study_uid = serializers.CharField(max_length=128, required=False, allow_blank=True)
    findings = serializers.CharField(required=False, allow_blank=True, default="")
    image_file = serializers.FileField(
        required=False, allow_null=True, validators=[validate_uploaded_file]
    )


class FinalizeRadiologyReportSerializer(serializers.Serializer):
    radiologist = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), required=False, allow_null=True
    )
    findings = serializers.CharField(required=False, allow_blank=True)
    impression = serializers.CharField()
    is_critical = serializers.BooleanField(required=False, default=False)

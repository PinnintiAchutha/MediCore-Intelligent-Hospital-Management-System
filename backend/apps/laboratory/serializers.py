"""Serializers for Laboratory test catalog, orders, and results."""
from __future__ import annotations

from rest_framework import serializers

from apps.laboratory.models import LabOrder, LabResult, LabTestCatalog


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


class LabTestCatalogSerializer(serializers.ModelSerializer):
    class Meta:
        model = LabTestCatalog
        fields = [
            "id",
            "hospital",
            "code",
            "name",
            "category",
            "sample_type",
            "normal_range_text",
            "unit",
            "price",
            "turnaround_hours",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]


class LabResultSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="lab_order.order_number", read_only=True)
    test_name = serializers.CharField(source="lab_order.test.name", read_only=True)
    verified_by_name = serializers.SerializerMethodField()

    class Meta:
        model = LabResult
        fields = [
            "id",
            "hospital",
            "lab_order",
            "order_number",
            "test_name",
            "result_value",
            "reference_range",
            "unit",
            "is_abnormal",
            "interpretation",
            "verified_by",
            "verified_by_name",
            "verified_at",
            "report_generated_at",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "verified_by",
            "verified_at",
            "report_generated_at",
            "created_at",
            "updated_at",
        ]

    def get_verified_by_name(self, obj: LabResult) -> str:
        return _display_name(obj.verified_by)


class LabOrderSerializer(serializers.ModelSerializer):
    test_name = serializers.CharField(source="test.name", read_only=True)
    test_code = serializers.CharField(source="test.code", read_only=True)
    sample_type = serializers.CharField(source="test.sample_type", read_only=True)
    patient_name = serializers.SerializerMethodField()
    patient_mrn = serializers.SerializerMethodField()
    ordered_by_name = serializers.SerializerMethodField()
    result = LabResultSerializer(read_only=True)

    class Meta:
        model = LabOrder
        fields = [
            "id",
            "hospital",
            "order_number",
            "patient",
            "patient_name",
            "patient_mrn",
            "ordered_by",
            "ordered_by_name",
            "test",
            "test_code",
            "test_name",
            "sample_type",
            "priority",
            "status",
            "sample_barcode",
            "sample_collected_at",
            "completed_at",
            "clinical_notes",
            "result",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "order_number",
            "status",
            "sample_barcode",
            "sample_collected_at",
            "completed_at",
            "created_at",
            "updated_at",
        ]
        extra_kwargs = {
            "ordered_by": {"required": False},
        }

    def get_patient_name(self, obj: LabOrder) -> str:
        return _display_name(obj.patient)

    def get_patient_mrn(self, obj: LabOrder) -> str:
        return (
            getattr(obj.patient, "mrn", None)
            or getattr(obj.patient, "medical_record_number", None)
            or str(obj.patient_id)
        )

    def get_ordered_by_name(self, obj: LabOrder) -> str:
        return _display_name(obj.ordered_by)


class CollectSampleSerializer(serializers.Serializer):
    sample_barcode = serializers.CharField(max_length=64, required=False, allow_blank=True)


class SubmitResultSerializer(serializers.Serializer):
    result_value = serializers.CharField(max_length=255)
    reference_range = serializers.CharField(max_length=200, required=False, allow_blank=True)
    unit = serializers.CharField(max_length=50, required=False, allow_blank=True)
    is_abnormal = serializers.BooleanField(required=False, default=False)
    interpretation = serializers.CharField(required=False, allow_blank=True, default="")

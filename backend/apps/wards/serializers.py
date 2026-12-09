"""Serializers for Ward Management and Bed Allocation."""
from __future__ import annotations

from rest_framework import serializers

from apps.wards.models import Bed, BedAllocation, Ward


class WardSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)
    available_beds_count = serializers.SerializerMethodField()
    occupied_beds_count = serializers.SerializerMethodField()

    class Meta:
        model = Ward
        fields = [
            "id",
            "hospital",
            "hospital_name",
            "department",
            "department_name",
            "code",
            "name",
            "ward_type",
            "floor",
            "total_beds",
            "gender_policy",
            "available_beds_count",
            "occupied_beds_count",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]

    def get_available_beds_count(self, obj: Ward) -> int:
        if hasattr(obj, "_available_beds_count"):
            return obj._available_beds_count
        return obj.beds.filter(is_active=True, status=Bed.Status.AVAILABLE).count()

    def get_occupied_beds_count(self, obj: Ward) -> int:
        if hasattr(obj, "_occupied_beds_count"):
            return obj._occupied_beds_count
        return obj.beds.filter(is_active=True, status=Bed.Status.OCCUPIED).count()

    def validate_department(self, department):
        request = self.context.get("request")
        if request and request.user.is_authenticated and request.user.hospital_id:
            if not (request.user.is_superuser or request.user.role == "super_admin"):
                if department.hospital_id != request.user.hospital_id:
                    raise serializers.ValidationError("Department does not belong to your hospital.")
        return department


class BedSerializer(serializers.ModelSerializer):
    ward_code = serializers.CharField(source="ward.code", read_only=True)
    ward_name = serializers.CharField(source="ward.name", read_only=True)
    ward_type = serializers.CharField(source="ward.ward_type", read_only=True)

    class Meta:
        model = Bed
        fields = [
            "id",
            "hospital",
            "ward",
            "ward_code",
            "ward_name",
            "ward_type",
            "bed_number",
            "bed_type",
            "status",
            "daily_rate",
            "features_json",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]

    def validate_ward(self, ward: Ward) -> Ward:
        request = self.context.get("request")
        if request and request.user.is_authenticated and request.user.hospital_id:
            if not (request.user.is_superuser or request.user.role == "super_admin"):
                if ward.hospital_id != request.user.hospital_id:
                    raise serializers.ValidationError("Ward does not belong to your hospital.")
        return ward


class BedAllocationSerializer(serializers.ModelSerializer):
    bed_number = serializers.CharField(source="bed.bed_number", read_only=True)
    ward_id = serializers.UUIDField(source="bed.ward_id", read_only=True)
    ward_name = serializers.CharField(source="bed.ward.name", read_only=True)
    patient_name = serializers.SerializerMethodField()
    allocated_by_name = serializers.SerializerMethodField()

    class Meta:
        model = BedAllocation
        fields = [
            "id",
            "hospital",
            "bed",
            "bed_number",
            "ward_id",
            "ward_name",
            "patient",
            "patient_name",
            "admission",
            "allocated_by",
            "allocated_by_name",
            "allocated_at",
            "released_at",
            "transfer_reason",
            "is_current",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "allocated_by", "allocated_at", "created_at", "updated_at"]

    def get_patient_name(self, obj: BedAllocation) -> str:
        return str(obj.patient) if obj.patient_id else ""

    def get_allocated_by_name(self, obj: BedAllocation) -> str:
        if not obj.allocated_by_id:
            return ""
        return obj.allocated_by.get_full_name() or obj.allocated_by.email


class BedAllocateSerializer(serializers.Serializer):
    """Input payload for allocating an available bed to a patient."""

    patient = serializers.UUIDField()
    admission = serializers.UUIDField(required=False, allow_null=True)
    transfer_reason = serializers.CharField(required=False, allow_blank=True, default="")


class BedReleaseSerializer(serializers.Serializer):
    """Input payload for releasing an occupied/reserved bed."""

    next_status = serializers.ChoiceField(
        choices=[Bed.Status.CLEANING, Bed.Status.AVAILABLE],
        default=Bed.Status.CLEANING,
    )
    transfer_reason = serializers.CharField(required=False, allow_blank=True, default="")

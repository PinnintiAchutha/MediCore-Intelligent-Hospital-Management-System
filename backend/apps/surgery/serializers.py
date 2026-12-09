"""Serializers for Operation Theatres and Surgery Scheduling."""
from __future__ import annotations

from rest_framework import serializers

from apps.surgery.models import OperationTheatre, SurgerySchedule


class OperationTheatreSerializer(serializers.ModelSerializer):
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)

    class Meta:
        model = OperationTheatre
        fields = [
            "id",
            "hospital",
            "hospital_name",
            "code",
            "name",
            "theatre_type",
            "floor",
            "status",
            "equipment_summary",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]


class SurgeryScheduleSerializer(serializers.ModelSerializer):
    patient_name = serializers.SerializerMethodField()
    lead_surgeon_name = serializers.SerializerMethodField()
    operation_theatre_code = serializers.CharField(source="operation_theatre.code", read_only=True)
    operation_theatre_name = serializers.CharField(source="operation_theatre.name", read_only=True)

    class Meta:
        model = SurgerySchedule
        fields = [
            "id",
            "hospital",
            "surgery_number",
            "patient",
            "patient_name",
            "lead_surgeon",
            "lead_surgeon_name",
            "anesthesiologist_name",
            "operation_theatre",
            "operation_theatre_code",
            "operation_theatre_name",
            "procedure_name",
            "scheduled_start",
            "scheduled_end",
            "status",
            "pre_op_checklist_done",
            "pre_op_checklist_json",
            "post_op_notes",
            "estimated_cost",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "surgery_number", "created_at", "updated_at"]

    def get_patient_name(self, obj: SurgerySchedule) -> str:
        return str(obj.patient) if obj.patient_id else ""

    def get_lead_surgeon_name(self, obj: SurgerySchedule) -> str:
        return str(obj.lead_surgeon) if obj.lead_surgeon_id else ""

    def validate(self, attrs):
        instance = self.instance
        operation_theatre = attrs.get(
            "operation_theatre",
            instance.operation_theatre if instance else None,
        )
        scheduled_start = attrs.get(
            "scheduled_start",
            instance.scheduled_start if instance else None,
        )
        scheduled_end = attrs.get(
            "scheduled_end",
            instance.scheduled_end if instance else None,
        )
        status_val = attrs.get(
            "status",
            instance.status if instance else SurgerySchedule.Status.SCHEDULED,
        )

        request = self.context.get("request")
        if operation_theatre and request and request.user.is_authenticated and request.user.hospital_id:
            if not (request.user.is_superuser or request.user.role == "super_admin"):
                if operation_theatre.hospital_id != request.user.hospital_id:
                    raise serializers.ValidationError(
                        {"operation_theatre": "Operation theatre does not belong to your hospital."}
                    )

        if scheduled_start and scheduled_end and scheduled_end <= scheduled_start:
            raise serializers.ValidationError(
                {"scheduled_end": "Scheduled end time must be after scheduled start time."}
            )

        if (
            operation_theatre
            and scheduled_start
            and scheduled_end
            and status_val in SurgerySchedule.ACTIVE_CONFLICT_STATUSES
        ):
            conflict_qs = SurgerySchedule.objects.filter(
                operation_theatre=operation_theatre,
                is_active=True,
                status__in=SurgerySchedule.ACTIVE_CONFLICT_STATUSES,
                scheduled_start__lt=scheduled_end,
                scheduled_end__gt=scheduled_start,
            )
            if instance is not None:
                conflict_qs = conflict_qs.exclude(pk=instance.pk)
            if conflict_qs.exists():
                raise serializers.ValidationError(
                    {
                        "operation_theatre": (
                            f"Operation theatre {operation_theatre.code} already has a conflicting "
                            "scheduled or in-progress surgery during this time window."
                        )
                    }
                )

        return attrs


class CompletePreOpSerializer(serializers.Serializer):
    """Payload for completing the pre-op surgical checklist."""

    pre_op_checklist_json = serializers.JSONField(required=False)


class CompleteSurgerySerializer(serializers.Serializer):
    """Payload for completing or moving a surgery to recovery."""

    post_op_notes = serializers.CharField(required=False, allow_blank=True, default="")
    next_status = serializers.ChoiceField(
        choices=[SurgerySchedule.Status.COMPLETED, SurgerySchedule.Status.RECOVERY],
        default=SurgerySchedule.Status.COMPLETED,
    )
    theatre_status = serializers.ChoiceField(
        choices=[OperationTheatre.Status.STERILIZING, OperationTheatre.Status.AVAILABLE],
        default=OperationTheatre.Status.STERILIZING,
    )

"""ViewSets for Operation Theatre and Surgery Scheduling APIs."""
from __future__ import annotations

from common.exceptions import BusinessRuleViolation
from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import ADMIN_ROLES, CLINICAL_ROLES, ROLE_PATIENT
from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.surgery.models import OperationTheatre, SurgerySchedule
from apps.surgery.serializers import (
    CompletePreOpSerializer,
    CompleteSurgerySerializer,
    OperationTheatreSerializer,
    SurgeryScheduleSerializer,
)


class OperationTheatreViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Hospital-scoped operation theatre management."""

    queryset = OperationTheatre.objects.select_related("hospital").all()
    serializer_class = OperationTheatreSerializer
    allowed_roles = ADMIN_ROLES | CLINICAL_ROLES
    read_roles = CLINICAL_ROLES
    search_fields = ["code", "name", "floor", "equipment_summary"]
    filterset_fields = ["theatre_type", "status", "hospital"]
    ordering_fields = ["code", "name", "status", "created_at"]


class SurgeryScheduleViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Surgery scheduling with OT conflict validation and surgical workflow actions."""

    queryset = SurgerySchedule.objects.select_related(
        "hospital",
        "patient",
        "lead_surgeon",
        "operation_theatre",
    ).all()
    serializer_class = SurgeryScheduleSerializer
    allowed_roles = CLINICAL_ROLES
    read_roles = CLINICAL_ROLES | {ROLE_PATIENT}
    search_fields = ["surgery_number", "procedure_name", "anesthesiologist_name", "operation_theatre__code"]
    filterset_fields = ["operation_theatre", "lead_surgeon", "patient", "status", "pre_op_checklist_done", "hospital"]
    ordering_fields = ["scheduled_start", "scheduled_end", "status", "estimated_cost", "created_at"]

    @staticmethod
    def _assert_no_ot_overlap(
        operation_theatre_id,
        scheduled_start,
        scheduled_end,
        status_val: str,
        exclude_pk=None,
    ) -> None:
        if status_val not in SurgerySchedule.ACTIVE_CONFLICT_STATUSES:
            return
        conflict_qs = SurgerySchedule.objects.filter(
            operation_theatre_id=operation_theatre_id,
            is_active=True,
            status__in=SurgerySchedule.ACTIVE_CONFLICT_STATUSES,
            scheduled_start__lt=scheduled_end,
            scheduled_end__gt=scheduled_start,
        )
        if exclude_pk is not None:
            conflict_qs = conflict_qs.exclude(pk=exclude_pk)
        if conflict_qs.exists():
            raise BusinessRuleViolation(
                "Operation theatre has an overlapping SCHEDULED or IN_PROGRESS surgery in this time range."
            )

    def perform_create(self, serializer):
        ot = serializer.validated_data["operation_theatre"]
        with transaction.atomic():
            locked_ot = OperationTheatre.objects.select_for_update().get(pk=ot.pk)
            self._assert_no_ot_overlap(
                operation_theatre_id=locked_ot.id,
                scheduled_start=serializer.validated_data["scheduled_start"],
                scheduled_end=serializer.validated_data["scheduled_end"],
                status_val=serializer.validated_data.get("status", SurgerySchedule.Status.SCHEDULED),
            )
            serializer.save(hospital_id=locked_ot.hospital_id)

    def perform_update(self, serializer):
        instance = serializer.instance
        ot = serializer.validated_data.get("operation_theatre", instance.operation_theatre)
        with transaction.atomic():
            locked_ot = OperationTheatre.objects.select_for_update().get(pk=ot.pk)
            self._assert_no_ot_overlap(
                operation_theatre_id=locked_ot.id,
                scheduled_start=serializer.validated_data.get("scheduled_start", instance.scheduled_start),
                scheduled_end=serializer.validated_data.get("scheduled_end", instance.scheduled_end),
                status_val=serializer.validated_data.get("status", instance.status),
                exclude_pk=instance.pk,
            )
            serializer.save(hospital_id=locked_ot.hospital_id)

    @action(detail=True, methods=["post"])
    def complete_pre_op(self, request, pk=None):
        """Mark the pre-operative checklist complete and advance SCHEDULED surgeries to PRE_OP."""
        input_serializer = CompletePreOpSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data

        surgery = self.get_object()
        if surgery.status not in {SurgerySchedule.Status.SCHEDULED, SurgerySchedule.Status.PRE_OP}:
            raise BusinessRuleViolation(
                f"Pre-op checklist cannot be completed when surgery status is '{surgery.status}'."
            )

        surgery.pre_op_checklist_done = True
        if "pre_op_checklist_json" in data:
            surgery.pre_op_checklist_json = data["pre_op_checklist_json"]
        if surgery.status == SurgerySchedule.Status.SCHEDULED:
            surgery.status = SurgerySchedule.Status.PRE_OP
        surgery.save(
            update_fields=[
                "pre_op_checklist_done",
                "pre_op_checklist_json",
                "status",
                "updated_at",
            ]
        )
        return Response(SurgeryScheduleSerializer(surgery).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"])
    def start_surgery(self, request, pk=None):
        """Start a scheduled/pre-op surgery and mark its operation theatre IN_USE."""
        target = self.get_object()
        with transaction.atomic():
            surgery = SurgerySchedule.objects.select_for_update().select_related("operation_theatre").get(pk=target.pk)
            ot = OperationTheatre.objects.select_for_update().get(pk=surgery.operation_theatre_id)

            if surgery.status not in {SurgerySchedule.Status.SCHEDULED, SurgerySchedule.Status.PRE_OP}:
                raise BusinessRuleViolation(
                    f"Surgery {surgery.surgery_number} cannot be started from status '{surgery.status}'."
                )
            if ot.status == OperationTheatre.Status.MAINTENANCE:
                raise BusinessRuleViolation(
                    f"Operation theatre {ot.code} is currently under maintenance."
                )
            in_progress_exists = (
                SurgerySchedule.objects.filter(
                    operation_theatre=ot,
                    is_active=True,
                    status=SurgerySchedule.Status.IN_PROGRESS,
                )
                .exclude(pk=surgery.pk)
                .exists()
            )
            if in_progress_exists:
                raise BusinessRuleViolation(
                    f"Operation theatre {ot.code} already has another surgery in progress."
                )

            surgery.status = SurgerySchedule.Status.IN_PROGRESS
            surgery.save(update_fields=["status", "updated_at"])

            ot.status = OperationTheatre.Status.IN_USE
            ot.save(update_fields=["status", "updated_at"])

        return Response(SurgeryScheduleSerializer(surgery).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"])
    def complete_surgery(self, request, pk=None):
        """Complete an in-progress/recovery surgery, save post-op notes, and update OT status."""
        input_serializer = CompleteSurgerySerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data

        target = self.get_object()
        with transaction.atomic():
            surgery = SurgerySchedule.objects.select_for_update().select_related("operation_theatre").get(pk=target.pk)
            ot = OperationTheatre.objects.select_for_update().get(pk=surgery.operation_theatre_id)

            if surgery.status not in {SurgerySchedule.Status.IN_PROGRESS, SurgerySchedule.Status.RECOVERY}:
                raise BusinessRuleViolation(
                    f"Surgery {surgery.surgery_number} cannot be completed from status '{surgery.status}'."
                )

            next_status = data["next_status"]
            surgery.status = next_status
            if data.get("post_op_notes"):
                surgery.post_op_notes = (
                    f"{surgery.post_op_notes}\n{data['post_op_notes']}".strip()
                    if surgery.post_op_notes
                    else data["post_op_notes"]
                )
            surgery.save(update_fields=["status", "post_op_notes", "updated_at"])

            if ot.status == OperationTheatre.Status.IN_USE:
                ot.status = data["theatre_status"]
                ot.save(update_fields=["status", "updated_at"])

        return Response(SurgeryScheduleSerializer(surgery).data, status=status.HTTP_200_OK)

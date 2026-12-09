"""ViewSets for Nursing Care Plans, MAR, and Shift Handovers APIs."""
from __future__ import annotations

from common.exceptions import BusinessRuleViolation
from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import CLINICAL_ROLES, ROLE_PATIENT
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.nursing.models import (
    MedicationAdministration,
    NursingCarePlan,
    NursingShiftHandover,
)
from apps.nursing.serializers import (
    MedicationActionSerializer,
    MedicationAdministrationSerializer,
    NursingCarePlanSerializer,
    NursingShiftHandoverSerializer,
)


class NursingCarePlanViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD for patient nursing care plans."""

    queryset = NursingCarePlan.objects.select_related(
        "hospital",
        "patient",
        "admission",
        "nurse",
    ).all()
    serializer_class = NursingCarePlanSerializer
    allowed_roles = CLINICAL_ROLES
    read_roles = CLINICAL_ROLES | {ROLE_PATIENT}
    search_fields = ["care_diagnosis", "goals", "interventions"]
    filterset_fields = ["patient", "admission", "nurse", "status", "hospital"]
    ordering_fields = ["created_at", "updated_at", "status"]

    def perform_create(self, serializer):
        kwargs = {}
        if "nurse" not in serializer.validated_data:
            kwargs["nurse"] = self.request.user
        if "hospital" not in serializer.validated_data:
            hospital_id = self.get_hospital_id()
            if hospital_id:
                kwargs["hospital_id"] = hospital_id
        serializer.save(**kwargs)


class MedicationAdministrationViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Medication Administration Record (MAR) management with administer & hold actions."""

    queryset = MedicationAdministration.objects.select_related(
        "hospital",
        "patient",
        "admission",
        "prescription_item",
        "administered_by",
    ).all()
    serializer_class = MedicationAdministrationSerializer
    allowed_roles = CLINICAL_ROLES
    read_roles = CLINICAL_ROLES | {ROLE_PATIENT}
    search_fields = ["medicine_name", "dose", "notes"]
    filterset_fields = ["patient", "admission", "route", "status", "hospital"]
    ordering_fields = ["scheduled_time", "administered_time", "status", "created_at"]

    @action(detail=True, methods=["post"])
    def administer(self, request, pk=None):
        """Record administration of a scheduled or held medication dose."""
        action_serializer = MedicationActionSerializer(data=request.data)
        action_serializer.is_valid(raise_exception=True)
        data = action_serializer.validated_data

        record = self.get_object()
        if record.status not in {
            MedicationAdministration.Status.SCHEDULED,
            MedicationAdministration.Status.HELD,
        }:
            raise BusinessRuleViolation(
                f"Cannot administer medication in status '{record.status}'."
            )

        record.status = MedicationAdministration.Status.ADMINISTERED
        record.administered_time = data.get("administered_time") or timezone.now()
        record.administered_by = request.user
        if data.get("notes"):
            record.notes = f"{record.notes}\n{data['notes']}".strip() if record.notes else data["notes"]
        record.save(
            update_fields=[
                "status",
                "administered_time",
                "administered_by",
                "notes",
                "updated_at",
            ]
        )
        return Response(MedicationAdministrationSerializer(record).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"])
    def hold(self, request, pk=None):
        """Place a scheduled medication dose on hold."""
        action_serializer = MedicationActionSerializer(data=request.data)
        action_serializer.is_valid(raise_exception=True)
        data = action_serializer.validated_data

        record = self.get_object()
        if record.status != MedicationAdministration.Status.SCHEDULED:
            raise BusinessRuleViolation(
                f"Only SCHEDULED medications can be held (current: '{record.status}')."
            )

        record.status = MedicationAdministration.Status.HELD
        if data.get("notes"):
            record.notes = f"{record.notes}\n{data['notes']}".strip() if record.notes else data["notes"]
        record.save(update_fields=["status", "notes", "updated_at"])
        return Response(MedicationAdministrationSerializer(record).data, status=status.HTTP_200_OK)


class NursingShiftHandoverViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Ward shift handover reports with acknowledgement workflow."""

    queryset = NursingShiftHandover.objects.select_related(
        "hospital",
        "ward",
        "outgoing_nurse",
        "incoming_nurse",
    ).all()
    serializer_class = NursingShiftHandoverSerializer
    allowed_roles = CLINICAL_ROLES
    read_roles = CLINICAL_ROLES
    search_fields = ["ward__name", "ward__code", "critical_alerts"]
    filterset_fields = ["ward", "shift_date", "shift_type", "outgoing_nurse", "incoming_nurse", "hospital"]
    ordering_fields = ["shift_date", "shift_type", "acknowledged_at", "created_at"]

    def perform_create(self, serializer):
        ward = serializer.validated_data["ward"]
        kwargs = {"hospital_id": ward.hospital_id}
        if "outgoing_nurse" not in serializer.validated_data:
            kwargs["outgoing_nurse"] = self.request.user
        serializer.save(**kwargs)

    @action(detail=True, methods=["post"])
    def acknowledge(self, request, pk=None):
        """Acknowledge receipt of a shift handover by the incoming nurse."""
        handover = self.get_object()
        if handover.acknowledged_at is not None:
            raise BusinessRuleViolation("Shift handover has already been acknowledged.")

        if handover.incoming_nurse_id is None:
            handover.incoming_nurse = request.user
        handover.acknowledged_at = timezone.now()
        handover.save(update_fields=["incoming_nurse", "acknowledged_at", "updated_at"])
        return Response(NursingShiftHandoverSerializer(handover).data, status=status.HTTP_200_OK)

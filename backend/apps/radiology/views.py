"""ViewSets for Radiology orders, imaging execution, and radiologist reporting."""
from __future__ import annotations

from common.exceptions import BusinessRuleViolation
from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import (
    LAB_RADIOLOGY_ROLES,
    ROLE_DOCTOR,
    ROLE_HOSPITAL_ADMIN,
    ROLE_LAB_TECH,
    ROLE_PATIENT,
    ROLE_SUPER_ADMIN,
)
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.radiology.models import ImagingRecord, RadiologyOrder, RadiologyOrderStatus
from apps.radiology.serializers import (
    CompleteImagingSerializer,
    FinalizeRadiologyReportSerializer,
    ImagingRecordSerializer,
    RadiologyOrderSerializer,
    ScheduleRadiologySerializer,
)


class RadiologyOrderViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Radiology order workflow: order, schedule, complete imaging, and finalize report."""

    queryset = (
        RadiologyOrder.objects.select_related(
            "patient",
            "ordered_by",
            "hospital",
            "imaging_record",
            "imaging_record__performed_by",
            "imaging_record__radiologist",
        )
        .all()
    )
    serializer_class = RadiologyOrderSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    allowed_roles = LAB_RADIOLOGY_ROLES
    read_roles = LAB_RADIOLOGY_ROLES | {ROLE_PATIENT}
    search_fields = ["order_number", "body_part", "clinical_indication", "modality"]
    filterset_fields = ["modality", "priority", "status", "patient", "hospital"]
    ordering_fields = ["created_at", "scheduled_at", "priority", "status"]

    def get_permissions(self):
        if self.action in {"schedule", "complete_imaging", "finalize_report"}:
            self.allowed_roles = {
                ROLE_SUPER_ADMIN,
                ROLE_HOSPITAL_ADMIN,
                ROLE_LAB_TECH,
                ROLE_DOCTOR,
            }
        else:
            self.allowed_roles = LAB_RADIOLOGY_ROLES
        return super().get_permissions()

    def perform_create(self, serializer):
        model = serializer.Meta.model
        has_hospital = any(f.name == "hospital" for f in model._meta.fields)
        kwargs = {}
        if has_hospital and "hospital" not in serializer.validated_data:
            hospital_id = self.get_hospital_id()
            if hospital_id:
                kwargs["hospital_id"] = hospital_id
        if "ordered_by" not in serializer.validated_data:
            kwargs["ordered_by"] = self.request.user
        serializer.save(**kwargs)

    @action(detail=True, methods=["post"])
    def schedule(self, request, pk=None):
        """Schedule a radiology order for an imaging appointment."""
        order = self.get_object()
        if order.status == RadiologyOrderStatus.CANCELLED:
            raise BusinessRuleViolation("Cannot schedule a cancelled radiology order.")
        if order.status in {RadiologyOrderStatus.COMPLETED, RadiologyOrderStatus.REPORTED}:
            raise BusinessRuleViolation("Cannot schedule an already completed or reported radiology order.")

        serializer = ScheduleRadiologySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order.scheduled_at = serializer.validated_data["scheduled_at"]
        order.status = RadiologyOrderStatus.SCHEDULED
        order.save(update_fields=["scheduled_at", "status", "updated_at"])
        return Response(RadiologyOrderSerializer(order).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"])
    def complete_imaging(self, request, pk=None):
        """Mark imaging acquisition complete and create/update the ImagingRecord."""
        order = self.get_object()
        if order.status == RadiologyOrderStatus.CANCELLED:
            raise BusinessRuleViolation("Cannot complete imaging for a cancelled radiology order.")
        if order.status == RadiologyOrderStatus.REPORTED:
            raise BusinessRuleViolation("Cannot alter imaging after the radiology report is finalized.")

        serializer = CompleteImagingSerializer(data=request.data or {})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        performed_by = data.get("performed_by") or request.user
        record, created = ImagingRecord.objects.get_or_create(
            radiology_order=order,
            defaults={
                "hospital": order.hospital,
                "performed_by": performed_by,
                "findings": data.get("findings", ""),
            },
        )
        if not created:
            record.performed_by = performed_by
            if "findings" in data and data["findings"]:
                record.findings = data["findings"]

        if data.get("study_uid"):
            record.study_uid = data["study_uid"]
        if data.get("image_file") is not None:
            record.image_file = data["image_file"]
        record.save()

        order.status = RadiologyOrderStatus.COMPLETED
        order.save(update_fields=["status", "updated_at"])
        order.refresh_from_db()
        return Response(RadiologyOrderSerializer(order).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"])
    def finalize_report(self, request, pk=None):
        """Finalize radiologist findings and impression and mark order as REPORTED."""
        order = self.get_object()
        if order.status == RadiologyOrderStatus.CANCELLED:
            raise BusinessRuleViolation("Cannot finalize report for a cancelled radiology order.")

        serializer = FinalizeRadiologyReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        radiologist = data.get("radiologist") or request.user
        record, _created = ImagingRecord.objects.get_or_create(
            radiology_order=order,
            defaults={"hospital": order.hospital},
        )
        if "findings" in data:
            record.findings = data["findings"]
        record.impression = data["impression"]
        record.is_critical = data.get("is_critical", False)
        record.radiologist = radiologist
        record.report_generated_at = timezone.now()
        record.save()

        order.status = RadiologyOrderStatus.REPORTED
        order.save(update_fields=["status", "updated_at"])
        order.refresh_from_db()
        return Response(RadiologyOrderSerializer(order).data, status=status.HTTP_200_OK)


class ImagingRecordViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD and retrieval for diagnostic imaging records."""

    queryset = ImagingRecord.objects.select_related(
        "radiology_order",
        "radiology_order__patient",
        "performed_by",
        "radiologist",
        "hospital",
    ).all()
    serializer_class = ImagingRecordSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN, ROLE_LAB_TECH, ROLE_DOCTOR}
    read_roles = LAB_RADIOLOGY_ROLES | {ROLE_PATIENT}
    search_fields = ["study_uid", "radiology_order__order_number", "findings", "impression"]
    filterset_fields = ["is_critical", "radiology_order", "hospital"]
    ordering_fields = ["created_at", "report_generated_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == ROLE_PATIENT and not (user.role == ROLE_SUPER_ADMIN or user.is_superuser):
            qs = qs.filter(radiology_order__patient__user=user)
        return qs

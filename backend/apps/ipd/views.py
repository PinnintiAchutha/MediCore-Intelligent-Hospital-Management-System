"""ViewSets for IPD Admissions, Ward Round Notes, and Discharge Summaries."""
from __future__ import annotations

from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import CLINICAL_ROLES, ROLE_PATIENT, ROLE_RECEPTIONIST
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.ipd.models import DischargeSummary, IPDAdmission, IPDRoundNote
from apps.ipd.serializers import (
    DischargeSummarySerializer,
    IPDAdmissionSerializer,
    IPDRoundNoteSerializer,
)
from apps.ipd.services import generate_discharge_pdf_bytes


class IPDAdmissionViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Inpatient admission CRUD scoped to the active hospital."""

    queryset = (
        IPDAdmission.objects.select_related(
            "patient",
            "attending_doctor",
            "attending_doctor__user",
            "department",
            "ward",
            "bed",
            "hospital",
        )
        .prefetch_related("round_notes")
        .all()
    )
    serializer_class = IPDAdmissionSerializer
    allowed_roles = CLINICAL_ROLES
    read_roles = CLINICAL_ROLES | {ROLE_RECEPTIONIST, ROLE_PATIENT}
    search_fields = [
        "admission_number",
        "admission_reason",
        "attending_doctor__user__first_name",
        "attending_doctor__user__last_name",
    ]
    filterset_fields = [
        "patient",
        "attending_doctor",
        "department",
        "ward",
        "bed",
        "admission_type",
        "status",
        "hospital",
    ]
    ordering_fields = ["admitted_at", "expected_discharge_at", "actual_discharge_at", "created_at"]


class IPDRoundNoteViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Physician ward round notes for IPD admissions."""

    queryset = IPDRoundNote.objects.select_related(
        "admission", "doctor", "doctor__user", "hospital"
    ).all()
    serializer_class = IPDRoundNoteSerializer
    allowed_roles = CLINICAL_ROLES
    read_roles = CLINICAL_ROLES
    search_fields = ["admission__admission_number", "clinical_status", "observations", "orders_summary"]
    filterset_fields = ["admission", "doctor", "hospital"]
    ordering_fields = ["round_datetime", "created_at"]


class DischargeSummaryViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Inpatient discharge summaries with finalization workflow."""

    queryset = DischargeSummary.objects.select_related(
        "admission", "admission__bed", "patient", "prepared_by", "hospital"
    ).all()
    serializer_class = DischargeSummarySerializer
    allowed_roles = CLINICAL_ROLES
    read_roles = CLINICAL_ROLES | {ROLE_RECEPTIONIST, ROLE_PATIENT}
    search_fields = [
        "admission__admission_number",
        "final_diagnosis",
        "hospital_course",
    ]
    filterset_fields = ["admission", "patient", "discharge_disposition", "is_finalized", "hospital"]
    ordering_fields = ["discharge_datetime", "created_at"]

    def perform_create(self, serializer):
        model = serializer.Meta.model
        has_hospital = any(f.name == "hospital" for f in model._meta.fields)
        kwargs = {}
        if has_hospital and "hospital" not in serializer.validated_data:
            hospital_id = self.get_hospital_id()
            if hospital_id:
                kwargs["hospital_id"] = hospital_id
        if "prepared_by" not in serializer.validated_data:
            kwargs["prepared_by"] = self.request.user
        if "patient" not in serializer.validated_data:
            admission = serializer.validated_data.get("admission")
            if admission is not None:
                kwargs["patient"] = admission.patient
        serializer.save(**kwargs)

    @action(detail=True, methods=["post"])
    def finalize(self, request, pk=None):
        """Finalize discharge summary, mark admission DISCHARGED, and set bed to CLEANING."""
        summary = self.get_object()
        if summary.is_finalized:
            return Response(
                {"detail": "Discharge summary is already finalized."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        now = timezone.now()
        discharge_dt = summary.discharge_datetime or now

        with transaction.atomic():
            summary.is_finalized = True
            summary.discharge_datetime = discharge_dt
            summary.save(update_fields=["is_finalized", "discharge_datetime", "updated_at"])

            admission = summary.admission
            admission.status = "DISCHARGED"
            admission.actual_discharge_at = discharge_dt
            admission.save(update_fields=["status", "actual_discharge_at", "updated_at"])

            if admission.bed_id:
                bed = admission.bed
                if hasattr(bed, "status"):
                    bed.status = "CLEANING"
                    update_fields = ["status"]
                    if hasattr(bed, "updated_at"):
                        update_fields.append("updated_at")
                    bed.save(update_fields=update_fields)

        summary.refresh_from_db()
        return Response(DischargeSummarySerializer(summary).data)

    @action(detail=True, methods=["get"])
    def download_summary(self, request, pk=None):
        """Download the IPD Discharge Summary as a formatted PDF."""
        summary = self.get_object()
        pdf_bytes = generate_discharge_pdf_bytes(summary)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'inline; filename="discharge-{summary.admission.admission_number}.pdf"'
        return response

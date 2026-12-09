"""ViewSets for Laboratory catalog, orders, sample collection, result verification, and PDF reports."""
from __future__ import annotations

import io
import textwrap
import uuid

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
from django.http import HttpResponse
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.laboratory.models import LabOrder, LabOrderStatus, LabResult, LabTestCatalog
from apps.laboratory.serializers import (
    CollectSampleSerializer,
    LabOrderSerializer,
    LabResultSerializer,
    LabTestCatalogSerializer,
    SubmitResultSerializer,
)


def _safe_name(obj, fallback: str = "N/A") -> str:
    if obj is None:
        return fallback
    full_name = getattr(obj, "full_name", None)
    if full_name:
        return str(full_name)
    get_full_name = getattr(obj, "get_full_name", None)
    if callable(get_full_name):
        val = get_full_name()
        if val:
            return val
    first = getattr(obj, "first_name", "")
    last = getattr(obj, "last_name", "")
    combined = f"{first} {last}".strip()
    return combined or str(obj)


def _generate_lab_report_pdf(order: LabOrder, result: LabResult) -> bytes:
    """Render a diagnostic laboratory report PDF using ReportLab canvas."""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    margin = 20 * mm

    hospital = order.hospital
    patient = order.patient
    test = order.test

    patient_name = _safe_name(patient)
    patient_mrn = (
        getattr(patient, "mrn", None)
        or getattr(patient, "medical_record_number", None)
        or str(order.patient_id)
    )
    ordered_by_name = _safe_name(order.ordered_by)
    verified_by_name = _safe_name(result.verified_by, fallback="Pending Verification")

    # Header bar
    y = height - 22 * mm
    pdf.setFillColor(colors.HexColor("#0F4C81"))
    pdf.rect(margin, y - 6 * mm, width - 2 * margin, 22 * mm, fill=1, stroke=0)

    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawString(margin + 6 * mm, y + 7 * mm, hospital.name.upper())
    pdf.setFont("Helvetica", 9)
    hospital_meta = f"{hospital.address}, {hospital.city}, {hospital.state} | Tel: {hospital.phone} | {hospital.accreditation}"
    pdf.drawString(margin + 6 * mm, y + 1 * mm, hospital_meta[:105])
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawRightString(width - margin - 6 * mm, y + 7 * mm, "LABORATORY REPORT")

    # Patient & Order Details
    y -= 16 * mm
    pdf.setFillColor(colors.black)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(margin, y, "Patient & Order Information")
    y -= 3 * mm
    pdf.setStrokeColor(colors.HexColor("#CBD5E1"))
    pdf.line(margin, y, width - margin, y)

    y -= 7 * mm
    pdf.setFont("Helvetica", 10)
    left_rows = [
        ("Patient Name:", patient_name),
        ("Patient MRN:", str(patient_mrn)),
        ("Ordered By:", ordered_by_name),
        ("Priority:", order.priority),
    ]
    right_rows = [
        ("Order Number:", order.order_number),
        ("Sample Barcode:", order.sample_barcode or "N/A"),
        (
            "Sample Collected:",
            order.sample_collected_at.strftime("%Y-%m-%d %H:%M UTC")
            if order.sample_collected_at
            else "N/A",
        ),
        ("Order Status:", order.status),
    ]

    for (l_label, l_val), (r_label, r_val) in zip(left_rows, right_rows):
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawString(margin, y, l_label)
        pdf.setFont("Helvetica", 9)
        pdf.drawString(margin + 32 * mm, y, str(l_val)[:40])

        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawString(width / 2 + 4 * mm, y, r_label)
        pdf.setFont("Helvetica", 9)
        pdf.drawString(width / 2 + 38 * mm, y, str(r_val)[:40])
        y -= 6 * mm

    # Test & Result Section
    y -= 6 * mm
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(margin, y, "Diagnostic Test Result")
    y -= 3 * mm
    pdf.line(margin, y, width - margin, y)
    y -= 8 * mm

    # Table Header
    pdf.setFillColor(colors.HexColor("#F1F5F9"))
    pdf.rect(margin, y - 2 * mm, width - 2 * margin, 8 * mm, fill=1, stroke=0)
    pdf.setFillColor(colors.black)
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(margin + 2 * mm, y, "Test")
    pdf.drawString(margin + 62 * mm, y, "Result")
    pdf.drawString(margin + 102 * mm, y, "Unit")
    pdf.drawString(margin + 125 * mm, y, "Reference Range")
    y -= 8 * mm

    pdf.setFont("Helvetica", 9)
    pdf.drawString(margin + 2 * mm, y, f"{test.code} - {test.name}"[:34])
    if result.is_abnormal:
        pdf.setFillColor(colors.HexColor("#B91C1C"))
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawString(margin + 62 * mm, y, f"{result.result_value} [ABNORMAL]"[:24])
        pdf.setFillColor(colors.black)
        pdf.setFont("Helvetica", 9)
    else:
        pdf.drawString(margin + 62 * mm, y, str(result.result_value)[:24])
    pdf.drawString(margin + 102 * mm, y, (result.unit or test.unit or "-")[:12])
    pdf.drawString(
        margin + 125 * mm,
        y,
        (result.reference_range or test.normal_range_text or "-")[:28],
    )
    y -= 6 * mm

    pdf.setFont("Helvetica", 8)
    pdf.setFillColor(colors.HexColor("#475569"))
    pdf.drawString(
        margin + 2 * mm,
        y,
        f"Category: {test.category} | Sample Type: {test.sample_type}",
    )
    pdf.setFillColor(colors.black)
    y -= 10 * mm

    # Interpretation
    if result.interpretation:
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(margin, y, "Clinical Interpretation")
        y -= 5 * mm
        pdf.setFont("Helvetica", 9)
        for line in textwrap.wrap(result.interpretation, width=92):
            pdf.drawString(margin, y, line)
            y -= 5 * mm
        y -= 4 * mm

    if order.clinical_notes:
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(margin, y, "Clinical Notes")
        y -= 5 * mm
        pdf.setFont("Helvetica", 9)
        for line in textwrap.wrap(order.clinical_notes, width=92):
            pdf.drawString(margin, y, line)
            y -= 5 * mm

    # Verification Signature Footer
    sig_y = 48 * mm
    pdf.setStrokeColor(colors.HexColor("#CBD5E1"))
    pdf.line(margin, sig_y + 18 * mm, width - margin, sig_y + 18 * mm)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(margin, sig_y + 11 * mm, "Verification & Authorization")
    pdf.setFont("Helvetica", 9)
    pdf.drawString(margin, sig_y + 4 * mm, f"Verified By: {verified_by_name}")
    pdf.drawString(
        margin,
        sig_y - 2 * mm,
        f"Verified At: {result.verified_at.strftime('%Y-%m-%d %H:%M UTC') if result.verified_at else 'Pending'}",
    )
    pdf.drawString(
        margin,
        sig_y - 8 * mm,
        f"Report Generated At: {result.report_generated_at.strftime('%Y-%m-%d %H:%M UTC') if result.report_generated_at else timezone.now().strftime('%Y-%m-%d %H:%M UTC')}",
    )

    pdf.line(width - margin - 60 * mm, sig_y + 2 * mm, width - margin, sig_y + 2 * mm)
    pdf.setFont("Helvetica", 8)
    pdf.drawCentredString(
        width - margin - 30 * mm,
        sig_y - 3 * mm,
        "Authorized Pathologist / Lab Signature",
    )

    pdf.showPage()
    pdf.save()
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes


class LabTestCatalogViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD for hospital laboratory test catalog."""

    queryset = LabTestCatalog.objects.select_related("hospital").all()
    serializer_class = LabTestCatalogSerializer
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN, ROLE_LAB_TECH}
    read_roles = LAB_RADIOLOGY_ROLES | {ROLE_PATIENT}
    search_fields = ["code", "name", "sample_type"]
    filterset_fields = ["category", "sample_type", "hospital"]
    ordering_fields = ["name", "code", "price", "turnaround_hours", "created_at"]


class LabOrderViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Laboratory order lifecycle: order, sample collection, result submission, verification, PDF report."""

    queryset = (
        LabOrder.objects.select_related("patient", "ordered_by", "test", "hospital", "result", "result__verified_by")
        .all()
    )
    serializer_class = LabOrderSerializer
    allowed_roles = LAB_RADIOLOGY_ROLES
    read_roles = LAB_RADIOLOGY_ROLES | {ROLE_PATIENT}
    search_fields = ["order_number", "sample_barcode", "test__name", "test__code"]
    filterset_fields = ["status", "priority", "patient", "test", "hospital"]
    ordering_fields = ["created_at", "priority", "status", "sample_collected_at"]

    def get_permissions(self):
        if self.action in {"collect_sample", "submit_result", "verify"}:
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
    def collect_sample(self, request, pk=None):
        """Mark sample as collected and generate a sample barcode."""
        order = self.get_object()
        if order.status == LabOrderStatus.CANCELLED:
            raise BusinessRuleViolation("Cannot collect sample for a cancelled lab order.")
        if order.status in {LabOrderStatus.COMPLETED, LabOrderStatus.VERIFIED}:
            raise BusinessRuleViolation("Sample cannot be collected after order completion.")

        serializer = CollectSampleSerializer(data=request.data or {})
        serializer.is_valid(raise_exception=True)
        barcode = serializer.validated_data.get("sample_barcode") or (
            f"BC-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
        )

        order.sample_barcode = barcode
        order.sample_collected_at = timezone.now()
        order.status = LabOrderStatus.SAMPLE_COLLECTED
        order.save(update_fields=["sample_barcode", "sample_collected_at", "status", "updated_at"])
        return Response(LabOrderSerializer(order).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"])
    def submit_result(self, request, pk=None):
        """Record or update laboratory test results for this order."""
        order = self.get_object()
        if order.status == LabOrderStatus.CANCELLED:
            raise BusinessRuleViolation("Cannot submit result for a cancelled lab order.")
        if order.status == LabOrderStatus.VERIFIED:
            raise BusinessRuleViolation("Cannot modify a verified lab result.")

        serializer = SubmitResultSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        reference_range = data.get("reference_range") or order.test.normal_range_text
        unit = data.get("unit") or order.test.unit

        result, _created = LabResult.objects.update_or_create(
            lab_order=order,
            defaults={
                "hospital": order.hospital,
                "result_value": data["result_value"],
                "reference_range": reference_range,
                "unit": unit,
                "is_abnormal": data.get("is_abnormal", False),
                "interpretation": data.get("interpretation", ""),
            },
        )

        order.status = LabOrderStatus.COMPLETED
        order.completed_at = timezone.now()
        order.save(update_fields=["status", "completed_at", "updated_at"])
        order.refresh_from_db()
        return Response(LabOrderSerializer(order).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"])
    def verify(self, request, pk=None):
        """Verify a completed lab result and mark the lab order as VERIFIED."""
        order = self.get_object()
        if order.status == LabOrderStatus.CANCELLED:
            raise BusinessRuleViolation("Cannot verify a cancelled lab order.")
        result = getattr(order, "result", None)
        if result is None:
            raise BusinessRuleViolation("Cannot verify order before a result has been submitted.")

        result.verified_by = request.user
        result.verified_at = timezone.now()
        result.save(update_fields=["verified_by", "verified_at", "updated_at"])

        order.status = LabOrderStatus.VERIFIED
        if not order.completed_at:
            order.completed_at = timezone.now()
            order.save(update_fields=["status", "completed_at", "updated_at"])
        else:
            order.save(update_fields=["status", "updated_at"])

        order.refresh_from_db()
        return Response(LabOrderSerializer(order).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get"])
    def download_report(self, request, pk=None):
        """Generate and stream a PDF laboratory report using ReportLab."""
        order = self.get_object()
        result = getattr(order, "result", None)
        if result is None:
            raise BusinessRuleViolation("Lab report is unavailable until results are submitted.")

        result.report_generated_at = timezone.now()
        result.save(update_fields=["report_generated_at", "updated_at"])

        pdf_bytes = _generate_lab_report_pdf(order, result)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="lab_report_{order.order_number}.pdf"'
        return response


class LabResultViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD and lookup for laboratory test results."""

    queryset = LabResult.objects.select_related(
        "lab_order", "lab_order__patient", "lab_order__test", "verified_by", "hospital"
    ).all()
    serializer_class = LabResultSerializer
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN, ROLE_LAB_TECH, ROLE_DOCTOR}
    read_roles = LAB_RADIOLOGY_ROLES | {ROLE_PATIENT}
    search_fields = ["lab_order__order_number", "result_value", "interpretation"]
    filterset_fields = ["is_abnormal", "lab_order", "hospital"]
    ordering_fields = ["created_at", "verified_at", "report_generated_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == ROLE_PATIENT and not (user.role == ROLE_SUPER_ADMIN or user.is_superuser):
            qs = qs.filter(lab_order__patient__user=user)
        return qs

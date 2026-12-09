"""ViewSets for Patient Management, Patient Documents, and Patient Portal."""
from __future__ import annotations

from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import (
    CLINICAL_ROLES,
    FINANCE_ROLES,
    FRONT_DESK_ROLES,
    LAB_RADIOLOGY_ROLES,
    PHARMACY_ROLES,
    ROLE_PATIENT,
)
from django.apps import apps
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.patients.models import Patient, PatientDocument
from apps.patients.serializers import PatientDocumentSerializer, PatientSerializer


def _safe_get_model(app_label: str, model_name: str):
    """Safely look up a Django model without hard-failing if an app is not yet loaded."""
    try:
        return apps.get_model(app_label, model_name)
    except LookupError:
        return None


def _get_upcoming_appointments(patient: Patient) -> list[dict]:
    Appointment = _safe_get_model("appointments", "Appointment")
    if Appointment is None:
        return []
    try:
        field_names = {f.name for f in Appointment._meta.fields}
        qs = Appointment.objects.filter(patient=patient, is_active=True)
        if "status" in field_names:
            qs = qs.exclude(status__in=["CANCELLED", "COMPLETED", "NO_SHOW"])

        today = timezone.localdate()
        date_field = None
        for candidate in ("appointment_date", "scheduled_date", "scheduled_at", "date"):
            if candidate in field_names:
                date_field = candidate
                break

        if date_field == "scheduled_at":
            qs = qs.filter(scheduled_at__gte=timezone.now()).order_by("scheduled_at")
        elif date_field:
            qs = qs.filter(**{f"{date_field}__gte": today}).order_by(date_field)
        else:
            qs = qs.order_by("-created_at")

        results = []
        for appt in qs[:10]:
            doctor_obj = getattr(appt, "doctor", None)
            doctor_name = ""
            if doctor_obj is not None:
                user_obj = getattr(doctor_obj, "user", None)
                if user_obj is not None:
                    doctor_name = user_obj.get_full_name() or user_obj.email
                else:
                    doctor_name = str(doctor_obj)
            dept_obj = getattr(appt, "department", None)
            results.append(
                {
                    "id": str(appt.id),
                    "appointment_number": getattr(appt, "appointment_number", ""),
                    "status": getattr(appt, "status", ""),
                    "date": str(getattr(appt, date_field, "")) if date_field else None,
                    "start_time": str(getattr(appt, "start_time", "")) if "start_time" in field_names else None,
                    "doctor_name": doctor_name,
                    "department_name": getattr(dept_obj, "name", "") if dept_obj else "",
                    "reason": getattr(appt, "reason", ""),
                }
            )
        return results
    except Exception:
        return []


def _get_recent_vitals(patient: Patient) -> list[dict]:
    try:
        from apps.emr.models import VitalSign
        from apps.emr.serializers import VitalSignSerializer

        vitals = VitalSign.objects.filter(patient=patient, is_active=True).order_by("-recorded_at", "-created_at")[:5]
        return VitalSignSerializer(vitals, many=True).data
    except Exception:
        return []


def _get_active_prescriptions(patient: Patient) -> list[dict]:
    Prescription = _safe_get_model("pharmacy", "Prescription")
    if Prescription is None:
        return []
    try:
        qs = (
            Prescription.objects.filter(
                patient=patient,
                is_active=True,
                status__in=["PENDING", "PARTIALLY_DISPENSED"],
            )
            .order_by("-prescribed_at", "-created_at")[:10]
        )
        results = []
        for rx in qs:
            doctor_obj = getattr(rx, "doctor", None)
            doctor_name = ""
            if doctor_obj is not None:
                user_obj = getattr(doctor_obj, "user", None)
                doctor_name = (user_obj.get_full_name() or user_obj.email) if user_obj else str(doctor_obj)
            results.append(
                {
                    "id": str(rx.id),
                    "prescription_number": rx.prescription_number,
                    "status": rx.status,
                    "prescribed_at": rx.prescribed_at.isoformat() if rx.prescribed_at else None,
                    "doctor_name": doctor_name,
                    "notes": rx.notes,
                }
            )
        return results
    except Exception:
        return []


def _get_lab_orders(patient: Patient) -> list[dict]:
    LabOrder = _safe_get_model("laboratory", "LabOrder")
    if LabOrder is None:
        return []
    try:
        field_names = {f.name for f in LabOrder._meta.fields}
        qs = LabOrder.objects.filter(patient=patient, is_active=True).order_by("-created_at")[:10]
        results = []
        for order in qs:
            test_obj = getattr(order, "test", None) or getattr(order, "lab_test", None)
            results.append(
                {
                    "id": str(order.id),
                    "order_number": getattr(order, "order_number", ""),
                    "status": getattr(order, "status", ""),
                    "priority": getattr(order, "priority", "") if "priority" in field_names else "",
                    "test_name": getattr(test_obj, "name", "") if test_obj else "",
                    "ordered_at": (
                        order.ordered_at.isoformat()
                        if hasattr(order, "ordered_at") and order.ordered_at
                        else order.created_at.isoformat()
                    ),
                }
            )
        return results
    except Exception:
        return []


def _get_unpaid_invoices_count(patient: Patient) -> int:
    Invoice = _safe_get_model("billing", "Invoice")
    if Invoice is None:
        return 0
    try:
        return Invoice.objects.filter(
            patient=patient,
            is_active=True,
            status__in=["ISSUED", "PARTIALLY_PAID", "OVERDUE"],
        ).count()
    except Exception:
        return 0


class PatientViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Full CRUD for patient demographics plus patient portal summary endpoints."""

    queryset = Patient.objects.select_related("hospital", "user").all()
    serializer_class = PatientSerializer
    allowed_roles = FRONT_DESK_ROLES
    read_roles = (
        FRONT_DESK_ROLES
        | CLINICAL_ROLES
        | PHARMACY_ROLES
        | LAB_RADIOLOGY_ROLES
        | FINANCE_ROLES
        | {ROLE_PATIENT}
    )
    search_fields = ["mrn", "first_name", "last_name", "phone", "email", "insurance_member_id"]
    filterset_fields = ["gender", "blood_group", "city", "hospital"]
    ordering_fields = ["created_at", "first_name", "last_name", "mrn", "date_of_birth"]

    def _resolve_target_patient(self, request) -> Patient | None:
        qs = self.get_queryset()
        if request.user.role == ROLE_PATIENT:
            return qs.filter(user=request.user).first()
        patient_id = request.query_params.get("patient_id")
        if patient_id:
            return qs.filter(id=patient_id).first()
        return qs.filter(user=request.user).first()

    @action(detail=False, methods=["get"], url_path="my_profile")
    def my_profile(self, request):
        """Return the authenticated patient's profile (or staff lookup via ?patient_id=)."""
        patient = self._resolve_target_patient(request)
        if patient is None:
            return Response(
                {"error": True, "detail": "Patient profile not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(PatientSerializer(patient, context=self.get_serializer_context()).data)

    @action(detail=False, methods=["get"], url_path="portal_summary")
    def portal_summary(self, request):
        """Return patient portal summary: appointments, vitals, prescriptions, labs, and unpaid invoices."""
        patient = self._resolve_target_patient(request)
        if patient is None:
            return Response(
                {"error": True, "detail": "Patient profile not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            {
                "patient": PatientSerializer(patient, context=self.get_serializer_context()).data,
                "upcoming_appointments": _get_upcoming_appointments(patient),
                "recent_vitals": _get_recent_vitals(patient),
                "active_prescriptions": _get_active_prescriptions(patient),
                "lab_orders": _get_lab_orders(patient),
                "unpaid_invoices_count": _get_unpaid_invoices_count(patient),
            }
        )


class PatientDocumentViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD and validated file upload management for patient documents."""

    queryset = PatientDocument.objects.select_related("hospital", "patient", "uploaded_by").all()
    serializer_class = PatientDocumentSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    allowed_roles = CLINICAL_ROLES | FRONT_DESK_ROLES | LAB_RADIOLOGY_ROLES
    read_roles = (
        CLINICAL_ROLES
        | FRONT_DESK_ROLES
        | LAB_RADIOLOGY_ROLES
        | PHARMACY_ROLES
        | {ROLE_PATIENT}
    )
    search_fields = [
        "title",
        "ocr_extracted_text",
        "ai_classified_category",
        "patient__mrn",
        "patient__first_name",
        "patient__last_name",
    ]
    filterset_fields = ["patient", "document_type", "hospital"]
    ordering_fields = ["created_at", "document_type", "title"]

    def perform_create(self, serializer):
        patient = serializer.validated_data.get("patient")
        hospital_id = patient.hospital_id if patient else self.get_hospital_id()
        kwargs = {"uploaded_by": self.request.user}
        if hospital_id:
            kwargs["hospital_id"] = hospital_id
        serializer.save(**kwargs)

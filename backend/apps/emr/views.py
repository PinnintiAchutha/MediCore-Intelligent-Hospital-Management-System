"""ViewSets for Electronic Medical Records (EMR) APIs."""
from __future__ import annotations

from common.exceptions import BusinessRuleViolation
from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import (
    CLINICAL_ROLES,
    LAB_RADIOLOGY_ROLES,
    PHARMACY_ROLES,
    ROLE_PATIENT,
    ROLE_SUPER_ADMIN,
)
from django.apps import apps
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.emr.clinical_rules import evaluate_medication_safety_for_patient
from apps.emr.models import Allergy, ClinicalNote, Diagnosis, MedicalRecord, VitalSign
from apps.emr.serializers import (
    AllergySerializer,
    ClinicalNoteSerializer,
    DiagnosisSerializer,
    MedicalRecordSerializer,
    VitalSignSerializer,
)
from apps.patients.models import Patient, PatientDocument


def _safe_get_model(app_label: str, model_name: str):
    try:
        return apps.get_model(app_label, model_name)
    except LookupError:
        return None


def _build_patient_timeline(patient: Patient, serializer_context: dict) -> dict:
    """Aggregate chronological clinical timeline data for a patient."""
    medical_record = MedicalRecord.objects.filter(patient=patient, is_active=True).first()
    vitals = VitalSign.objects.filter(patient=patient, is_active=True).order_by("-recorded_at", "-created_at")[:25]
    allergies = Allergy.objects.filter(patient=patient, is_active=True).order_by("-created_at")[:25]
    diagnoses = Diagnosis.objects.filter(patient=patient, is_active=True).order_by("-diagnosed_at", "-created_at")[:25]
    clinical_notes = ClinicalNote.objects.filter(patient=patient, is_active=True).order_by("-created_at")[:25]
    documents = PatientDocument.objects.filter(patient=patient, is_active=True).order_by("-created_at")[:25]

    events: list[dict] = []

    for v in vitals:
        events.append(
            {
                "type": "VITAL_SIGN",
                "id": str(v.id),
                "timestamp": (v.recorded_at or v.created_at).isoformat(),
                "title": "Abnormal Vitals Recorded" if v.is_abnormal else "Vitals Recorded",
                "details": {
                    "temperature_c": str(v.temperature_c) if v.temperature_c is not None else None,
                    "heart_rate_bpm": v.heart_rate_bpm,
                    "bp": f"{v.systolic_bp}/{v.diastolic_bp}" if v.systolic_bp and v.diastolic_bp else None,
                    "spo2_pct": str(v.spo2_pct) if v.spo2_pct is not None else None,
                    "bmi": str(v.bmi) if v.bmi is not None else None,
                    "is_abnormal": v.is_abnormal,
                },
            }
        )

    for a in allergies:
        events.append(
            {
                "type": "ALLERGY",
                "id": str(a.id),
                "timestamp": a.created_at.isoformat(),
                "title": f"Allergy: {a.allergen} ({a.severity})",
                "details": {
                    "allergy_type": a.allergy_type,
                    "severity": a.severity,
                    "status": a.status,
                    "reaction": a.reaction,
                },
            }
        )

    for d in diagnoses:
        code_prefix = f"[{d.icd10_code}] " if d.icd10_code else ""
        events.append(
            {
                "type": "DIAGNOSIS",
                "id": str(d.id),
                "timestamp": (d.diagnosed_at or d.created_at).isoformat(),
                "title": f"Diagnosis: {code_prefix}{d.description}",
                "details": {
                    "icd10_code": d.icd10_code,
                    "diagnosis_type": d.diagnosis_type,
                    "status": d.status,
                },
            }
        )

    for n in clinical_notes:
        events.append(
            {
                "type": "CLINICAL_NOTE",
                "id": str(n.id),
                "timestamp": n.created_at.isoformat(),
                "title": f"{n.get_note_type_display()} ({'Signed' if n.is_signed else 'Draft'})",
                "details": {
                    "note_type": n.note_type,
                    "encounter_ref": n.encounter_ref,
                    "is_signed": n.is_signed,
                    "assessment": n.assessment[:200],
                },
            }
        )

    for doc in documents:
        events.append(
            {
                "type": "DOCUMENT",
                "id": str(doc.id),
                "timestamp": doc.created_at.isoformat(),
                "title": f"Document: {doc.title}",
                "details": {
                    "document_type": doc.document_type,
                    "ai_classified_category": doc.ai_classified_category,
                },
            }
        )

    # Optionally include cross-module clinical encounters if those apps exist
    for app_label, model_name, event_type, label in (
        ("appointments", "Appointment", "APPOINTMENT", "Appointment"),
        ("opd", "OPDVisit", "OPD_VISIT", "OPD Visit"),
        ("ipd", "IPDAdmission", "IPD_ADMISSION", "IPD Admission"),
        ("pharmacy", "Prescription", "PRESCRIPTION", "Prescription"),
        ("laboratory", "LabOrder", "LAB_ORDER", "Lab Order"),
    ):
        model_cls = _safe_get_model(app_label, model_name)
        if model_cls is None:
            continue
        try:
            for item in model_cls.objects.filter(patient=patient, is_active=True).order_by("-created_at")[:15]:
                ts = (
                    getattr(item, "prescribed_at", None)
                    or getattr(item, "admission_date", None)
                    or getattr(item, "visit_date", None)
                    or item.created_at
                )
                events.append(
                    {
                        "type": event_type,
                        "id": str(item.id),
                        "timestamp": ts.isoformat() if hasattr(ts, "isoformat") else str(ts),
                        "title": f"{label}: {str(item)}",
                        "details": {"status": getattr(item, "status", "")},
                    }
                )
        except Exception:
            continue

    events.sort(key=lambda e: e["timestamp"], reverse=True)

    return {
        "patient": {
            "id": str(patient.id),
            "mrn": patient.mrn,
            "full_name": patient.full_name,
            "gender": patient.gender,
            "blood_group": patient.blood_group,
            "date_of_birth": str(patient.date_of_birth) if patient.date_of_birth else None,
        },
        "medical_record": MedicalRecordSerializer(medical_record, context=serializer_context).data
        if medical_record
        else None,
        "vitals": VitalSignSerializer(vitals, many=True, context=serializer_context).data,
        "allergies": AllergySerializer(allergies, many=True, context=serializer_context).data,
        "diagnoses": DiagnosisSerializer(diagnoses, many=True, context=serializer_context).data,
        "clinical_notes": ClinicalNoteSerializer(clinical_notes, many=True, context=serializer_context).data,
        "events": events,
    }


class EMRPatientScopedCreateMixin(HospitalTenantQuerysetMixin):
    """Shared creation logic deriving hospital_id from the target patient."""

    def _resolve_hospital_id(self, serializer) -> str | None:
        patient = serializer.validated_data.get("patient")
        if patient is not None:
            return patient.hospital_id
        return self.get_hospital_id()


class MedicalRecordViewSet(EMRPatientScopedCreateMixin, viewsets.ModelViewSet):
    """CRUD and longitudinal clinical timeline for patient medical records."""

    queryset = MedicalRecord.objects.select_related("hospital", "patient", "created_by").all()
    serializer_class = MedicalRecordSerializer
    allowed_roles = CLINICAL_ROLES
    read_roles = CLINICAL_ROLES | LAB_RADIOLOGY_ROLES | PHARMACY_ROLES | {ROLE_PATIENT}
    search_fields = [
        "record_number",
        "primary_complaint",
        "summary",
        "patient__mrn",
        "patient__first_name",
        "patient__last_name",
    ]
    filterset_fields = ["patient", "hospital"]
    ordering_fields = ["created_at", "updated_at", "record_number"]

    def perform_create(self, serializer):
        kwargs = {"created_by": self.request.user}
        hospital_id = self._resolve_hospital_id(serializer)
        if hospital_id:
            kwargs["hospital_id"] = hospital_id
        serializer.save(**kwargs)

    @action(detail=False, methods=["get"], url_path="patient_timeline")
    def patient_timeline(self, request):
        """Return longitudinal clinical timeline by ?patient_id= (or self for PATIENT role)."""
        user = request.user
        patient_qs = Patient.objects.filter(is_active=True)
        if not (user.is_superuser or user.role == ROLE_SUPER_ADMIN):
            if user.hospital_id:
                patient_qs = patient_qs.filter(hospital_id=user.hospital_id)
            else:
                patient_qs = patient_qs.none()

        if user.role == ROLE_PATIENT:
            patient = patient_qs.filter(user=user).first()
        else:
            patient_id = request.query_params.get("patient_id")
            if not patient_id:
                return Response(
                    {"error": True, "detail": "patient_id query parameter is required."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            patient = patient_qs.filter(id=patient_id).first()

        if patient is None:
            return Response(
                {"error": True, "detail": "Patient not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(_build_patient_timeline(patient, self.get_serializer_context()))

    @action(detail=True, methods=["get"], url_path="patient_timeline", url_name="detail-patient-timeline")
    def record_patient_timeline(self, request, pk=None):
        """Return longitudinal clinical timeline for the patient of a specific medical record."""
        record = self.get_object()
        return Response(_build_patient_timeline(record.patient, self.get_serializer_context()))


class VitalSignViewSet(EMRPatientScopedCreateMixin, viewsets.ModelViewSet):
    """CRUD for patient vital signs with automatic BMI and abnormality flagging."""

    queryset = VitalSign.objects.select_related("hospital", "patient", "recorded_by").all()
    serializer_class = VitalSignSerializer
    allowed_roles = CLINICAL_ROLES
    read_roles = CLINICAL_ROLES | LAB_RADIOLOGY_ROLES | PHARMACY_ROLES | {ROLE_PATIENT}
    search_fields = ["patient__mrn", "patient__first_name", "patient__last_name"]
    filterset_fields = ["patient", "is_abnormal", "hospital"]
    ordering_fields = ["recorded_at", "created_at", "temperature_c", "heart_rate_bpm", "bmi"]

    def perform_create(self, serializer):
        kwargs = {"recorded_by": self.request.user}
        hospital_id = self._resolve_hospital_id(serializer)
        if hospital_id:
            kwargs["hospital_id"] = hospital_id
        serializer.save(**kwargs)


class AllergyViewSet(EMRPatientScopedCreateMixin, viewsets.ModelViewSet):
    """CRUD for patient allergies and reaction severity tracking."""

    queryset = Allergy.objects.select_related("hospital", "patient", "verified_by").all()
    serializer_class = AllergySerializer
    allowed_roles = CLINICAL_ROLES
    read_roles = CLINICAL_ROLES | PHARMACY_ROLES | LAB_RADIOLOGY_ROLES | {ROLE_PATIENT}
    search_fields = ["allergen", "reaction", "patient__mrn", "patient__first_name", "patient__last_name"]
    filterset_fields = ["patient", "allergy_type", "severity", "status", "hospital"]
    ordering_fields = ["created_at", "onset_date", "severity", "allergen"]

    def perform_create(self, serializer):
        kwargs = {"verified_by": self.request.user}
        hospital_id = self._resolve_hospital_id(serializer)
        if hospital_id:
            kwargs["hospital_id"] = hospital_id
        serializer.save(**kwargs)


class DiagnosisViewSet(EMRPatientScopedCreateMixin, viewsets.ModelViewSet):
    """CRUD for ICD-10 patient diagnoses."""

    queryset = Diagnosis.objects.select_related("hospital", "patient", "doctor").all()
    serializer_class = DiagnosisSerializer
    allowed_roles = CLINICAL_ROLES
    read_roles = CLINICAL_ROLES | PHARMACY_ROLES | LAB_RADIOLOGY_ROLES | {ROLE_PATIENT}
    search_fields = [
        "icd10_code",
        "description",
        "notes",
        "patient__mrn",
        "patient__first_name",
        "patient__last_name",
    ]
    filterset_fields = ["patient", "diagnosis_type", "status", "doctor", "hospital"]
    ordering_fields = ["diagnosed_at", "created_at", "icd10_code"]

    def perform_create(self, serializer):
        kwargs = {}
        if "doctor" not in serializer.validated_data or serializer.validated_data.get("doctor") is None:
            kwargs["doctor"] = self.request.user
        hospital_id = self._resolve_hospital_id(serializer)
        if hospital_id:
            kwargs["hospital_id"] = hospital_id
        serializer.save(**kwargs)


class ClinicalNoteViewSet(EMRPatientScopedCreateMixin, viewsets.ModelViewSet):
    """CRUD and electronic signing workflow for SOAP and clinical progress notes."""

    queryset = ClinicalNote.objects.select_related("hospital", "patient", "author").all()
    serializer_class = ClinicalNoteSerializer
    allowed_roles = CLINICAL_ROLES
    read_roles = CLINICAL_ROLES | {ROLE_PATIENT}
    search_fields = [
        "subjective",
        "objective",
        "assessment",
        "plan",
        "encounter_ref",
        "patient__mrn",
        "patient__first_name",
        "patient__last_name",
    ]
    filterset_fields = ["patient", "note_type", "is_signed", "author", "encounter_ref", "hospital"]
    ordering_fields = ["created_at", "signed_at", "note_type"]

    def perform_create(self, serializer):
        kwargs = {"author": self.request.user}
        hospital_id = self._resolve_hospital_id(serializer)
        if hospital_id:
            kwargs["hospital_id"] = hospital_id
        serializer.save(**kwargs)

    def perform_update(self, serializer):
        if serializer.instance.is_signed:
            raise BusinessRuleViolation("Signed clinical notes cannot be modified.")
        super().perform_update(serializer)

    def perform_destroy(self, instance):
        if instance.is_signed:
            raise BusinessRuleViolation("Signed clinical notes cannot be deleted.")
        super().perform_destroy(instance)

    @action(detail=True, methods=["post"])
    def sign(self, request, pk=None):
        """Electronically sign and lock a clinical note."""
        note = self.get_object()
        if note.is_signed:
            raise BusinessRuleViolation("Clinical note is already signed.")
        note.is_signed = True
        note.signed_at = timezone.now()
        if not note.author_id:
            note.author = request.user
        note.save(update_fields=["is_signed", "signed_at", "author", "updated_at"])
        return Response(ClinicalNoteSerializer(note, context=self.get_serializer_context()).data)


class ClinicalSafetyCheckView(APIView):
    """Screen proposed medications against patient allergies, drug interactions, and vitals."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        role = getattr(request.user, "role", "")
        if role not in (CLINICAL_ROLES | PHARMACY_ROLES | {ROLE_SUPER_ADMIN}):
            return Response({"error": True, "detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
        patient_id = request.data.get("patient")
        medications = request.data.get("medications") or []
        if not patient_id:
            raise BusinessRuleViolation("'patient' UUID is required.")
        if not isinstance(medications, list):
            raise BusinessRuleViolation("'medications' must be a list of drug names.")
        patient = Patient.objects.filter(pk=patient_id, is_active=True).first()
        if patient is None:
            return Response({"error": True, "detail": "Patient not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(evaluate_medication_safety_for_patient(str(patient.id), [str(m) for m in medications]))

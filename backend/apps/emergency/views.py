"""ViewSets for Emergency Department visits and ESI Triage assessments."""
from __future__ import annotations

from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import CLINICAL_ROLES, FRONT_DESK_ROLES
from rest_framework import viewsets

from apps.emergency.models import EmergencyVisit, TriageAssessment
from apps.emergency.serializers import EmergencyVisitSerializer, TriageAssessmentSerializer


class EmergencyVisitViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Emergency Department visit CRUD scoped to the active hospital."""

    queryset = (
        EmergencyVisit.objects.select_related(
            "patient", "assigned_doctor", "assigned_doctor__user", "hospital"
        )
        .prefetch_related("triage_assessments", "triage_assessments__triaged_by")
        .all()
    )
    serializer_class = EmergencyVisitSerializer
    allowed_roles = FRONT_DESK_ROLES
    read_roles = FRONT_DESK_ROLES
    search_fields = ["er_number", "temporary_name", "chief_complaint", "disposition"]
    filterset_fields = ["patient", "assigned_doctor", "arrival_mode", "status", "hospital"]
    ordering_fields = ["arrival_time", "disposition_time", "created_at"]


class TriageAssessmentViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Emergency Severity Index (ESI) triage assessment management."""

    queryset = TriageAssessment.objects.select_related(
        "emergency_visit", "triaged_by", "hospital"
    ).all()
    serializer_class = TriageAssessmentSerializer
    allowed_roles = CLINICAL_ROLES
    read_roles = FRONT_DESK_ROLES
    search_fields = ["emergency_visit__er_number", "red_flags", "triage_notes"]
    filterset_fields = ["emergency_visit", "esi_level", "triaged_by", "hospital"]
    ordering_fields = ["esi_level", "pain_score", "triaged_at", "created_at"]

    def perform_create(self, serializer):
        model = serializer.Meta.model
        has_hospital = any(f.name == "hospital" for f in model._meta.fields)
        kwargs = {}
        if has_hospital and "hospital" not in serializer.validated_data:
            hospital_id = self.get_hospital_id()
            if hospital_id:
                kwargs["hospital_id"] = hospital_id
        if "triaged_by" not in serializer.validated_data:
            kwargs["triaged_by"] = self.request.user
        serializer.save(**kwargs)

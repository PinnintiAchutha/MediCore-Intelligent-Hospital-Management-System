"""ViewSet for OPD visits and consultation lifecycle actions."""
from __future__ import annotations

from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import CLINICAL_ROLES, FRONT_DESK_ROLES, ROLE_PATIENT, user_has_role
from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.opd.models import OPDVisit
from apps.opd.serializers import OPDVisitSerializer


class OPDVisitViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Outpatient Department visit CRUD and consultation transition actions."""

    queryset = OPDVisit.objects.select_related(
        "patient", "doctor", "doctor__user", "department", "appointment", "hospital"
    ).all()
    serializer_class = OPDVisitSerializer
    allowed_roles = FRONT_DESK_ROLES
    read_roles = FRONT_DESK_ROLES | {ROLE_PATIENT}
    search_fields = [
        "visit_number",
        "chief_complaint",
        "symptoms",
        "doctor__user__first_name",
        "doctor__user__last_name",
    ]
    filterset_fields = ["doctor", "patient", "department", "status", "hospital"]
    ordering_fields = ["created_at", "consultation_started_at", "follow_up_date"]

    @action(detail=True, methods=["post"])
    def start_consultation(self, request, pk=None):
        """Start clinical consultation for an OPD visit."""
        if not user_has_role(request.user, CLINICAL_ROLES):
            return Response(
                {"detail": "Only clinical staff can start an OPD consultation."},
                status=status.HTTP_403_FORBIDDEN,
            )

        visit = self.get_object()
        if visit.status == "COMPLETED":
            return Response(
                {"detail": "Consultation is already completed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        now = timezone.now()
        with transaction.atomic():
            visit.status = "IN_CONSULTATION"
            if not visit.consultation_started_at:
                visit.consultation_started_at = now
            visit.save(update_fields=["status", "consultation_started_at", "updated_at"])

            if visit.appointment_id and visit.appointment.status not in {"COMPLETED", "CANCELLED"}:
                visit.appointment.status = "IN_PROGRESS"
                visit.appointment.save(update_fields=["status", "updated_at"])
                queue_entry = getattr(visit.appointment, "queue_entry", None)
                if queue_entry is not None:
                    queue_entry.queue_status = "IN_CONSULTATION"
                    if not queue_entry.called_at:
                        queue_entry.called_at = now
                    queue_entry.save(update_fields=["queue_status", "called_at", "updated_at"])

        visit.refresh_from_db()
        return Response(OPDVisitSerializer(visit).data)

    @action(detail=True, methods=["post"])
    def complete_consultation(self, request, pk=None):
        """Complete an OPD consultation and optionally update clinical findings/plan."""
        if not user_has_role(request.user, CLINICAL_ROLES):
            return Response(
                {"detail": "Only clinical staff can complete an OPD consultation."},
                status=status.HTTP_403_FORBIDDEN,
            )

        visit = self.get_object()
        if visit.status == "COMPLETED":
            return Response(
                {"detail": "Consultation is already completed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        now = timezone.now()
        with transaction.atomic():
            for field in ("clinical_findings", "treatment_plan", "follow_up_date", "symptoms"):
                if field in request.data:
                    setattr(visit, field, request.data[field])
            if not visit.consultation_started_at:
                visit.consultation_started_at = now
            visit.status = "COMPLETED"
            visit.consultation_ended_at = now
            visit.save()

            if visit.appointment_id and visit.appointment.status != "CANCELLED":
                visit.appointment.status = "COMPLETED"
                visit.appointment.save(update_fields=["status", "updated_at"])
                queue_entry = getattr(visit.appointment, "queue_entry", None)
                if queue_entry is not None:
                    queue_entry.queue_status = "DONE"
                    queue_entry.completed_at = now
                    queue_entry.save(update_fields=["queue_status", "completed_at", "updated_at"])

        visit.refresh_from_db()
        return Response(OPDVisitSerializer(visit).data)

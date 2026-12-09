"""ViewSets for Appointment scheduling, queue management, and workflow transitions."""
from __future__ import annotations

from datetime import date

from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import FRONT_DESK_ROLES, ROLE_PATIENT
from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.appointments.availability_service import compute_available_slots
from apps.appointments.models import Appointment, AppointmentQueue
from apps.appointments.serializers import AppointmentQueueSerializer, AppointmentSerializer
from apps.doctors.models import Doctor


class AppointmentViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Appointment CRUD and lifecycle state-transition actions."""

    queryset = (
        Appointment.objects.select_related(
            "patient", "doctor", "doctor__user", "department", "hospital", "queue_entry"
        )
        .all()
    )
    serializer_class = AppointmentSerializer
    allowed_roles = FRONT_DESK_ROLES | {ROLE_PATIENT}
    read_roles = FRONT_DESK_ROLES | {ROLE_PATIENT}
    search_fields = [
        "appointment_number",
        "doctor__user__first_name",
        "doctor__user__last_name",
        "reason",
    ]
    filterset_fields = [
        "doctor",
        "patient",
        "department",
        "scheduled_date",
        "visit_type",
        "status",
        "hospital",
    ]
    ordering_fields = ["scheduled_date", "scheduled_time", "noshow_risk_score", "created_at"]

    @action(detail=True, methods=["post"])
    def check_in(self, request, pk=None):
        """Check in a scheduled appointment and issue an AppointmentQueue token."""
        appointment = self.get_object()
        if appointment.status in {"CANCELLED", "COMPLETED", "NO_SHOW"}:
            return Response(
                {"detail": f"Cannot check in an appointment with status '{appointment.status}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        priority_score = float(request.data.get("priority_score", 0.0) or 0.0)
        now = timezone.now()

        with transaction.atomic():
            appointment.status = "CHECKED_IN"
            if not appointment.checked_in_at:
                appointment.checked_in_at = now
            appointment.save(update_fields=["status", "checked_in_at", "updated_at"])

            queue_entry = getattr(appointment, "queue_entry", None)
            if queue_entry is None:
                max_token = (
                    AppointmentQueue.objects.filter(
                        hospital_id=appointment.hospital_id,
                        appointment__scheduled_date=appointment.scheduled_date,
                        is_active=True,
                    ).aggregate(max_token=Max("token_number"))["max_token"]
                    or 0
                )
                AppointmentQueue.objects.create(
                    hospital_id=appointment.hospital_id,
                    appointment=appointment,
                    token_number=max_token + 1,
                    queue_status="WAITING",
                    priority_score=priority_score,
                )

        appointment.refresh_from_db()
        return Response(AppointmentSerializer(appointment).data)

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        """Mark an appointment as in-progress and update its queue entry."""
        appointment = self.get_object()
        if appointment.status in {"CANCELLED", "COMPLETED", "NO_SHOW"}:
            return Response(
                {"detail": f"Cannot start an appointment with status '{appointment.status}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        now = timezone.now()
        with transaction.atomic():
            appointment.status = "IN_PROGRESS"
            appointment.save(update_fields=["status", "updated_at"])
            queue_entry = getattr(appointment, "queue_entry", None)
            if queue_entry is not None:
                queue_entry.queue_status = "IN_CONSULTATION"
                if not queue_entry.called_at:
                    queue_entry.called_at = now
                queue_entry.save(update_fields=["queue_status", "called_at", "updated_at"])

        appointment.refresh_from_db()
        return Response(AppointmentSerializer(appointment).data)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        """Mark an appointment as completed and finish its queue entry."""
        appointment = self.get_object()
        if appointment.status in {"CANCELLED", "NO_SHOW"}:
            return Response(
                {"detail": f"Cannot complete an appointment with status '{appointment.status}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        now = timezone.now()
        with transaction.atomic():
            appointment.status = "COMPLETED"
            appointment.save(update_fields=["status", "updated_at"])
            queue_entry = getattr(appointment, "queue_entry", None)
            if queue_entry is not None:
                queue_entry.queue_status = "DONE"
                queue_entry.completed_at = now
                queue_entry.save(update_fields=["queue_status", "completed_at", "updated_at"])

        appointment.refresh_from_db()
        return Response(AppointmentSerializer(appointment).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """Cancel an appointment with an optional cancellation reason."""
        appointment = self.get_object()
        if appointment.status == "COMPLETED":
            return Response(
                {"detail": "Cannot cancel a completed appointment."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        reason = request.data.get("cancelled_reason") or request.data.get("reason") or ""
        with transaction.atomic():
            appointment.status = "CANCELLED"
            appointment.cancelled_reason = reason
            appointment.save(update_fields=["status", "cancelled_reason", "updated_at"])
            queue_entry = getattr(appointment, "queue_entry", None)
            if queue_entry is not None:
                queue_entry.queue_status = "SKIPPED"
                queue_entry.save(update_fields=["queue_status", "updated_at"])

        appointment.refresh_from_db()
        return Response(AppointmentSerializer(appointment).data)

    @action(detail=True, methods=["post"])
    def mark_noshow(self, request, pk=None):
        """Mark an appointment as no-show and skip any active queue entry."""
        appointment = self.get_object()
        if appointment.status in {"COMPLETED", "CANCELLED"}:
            return Response(
                {"detail": f"Cannot mark no-show for status '{appointment.status}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            appointment.status = "NO_SHOW"
            appointment.save(update_fields=["status", "updated_at"])
            queue_entry = getattr(appointment, "queue_entry", None)
            if queue_entry is not None:
                queue_entry.queue_status = "SKIPPED"
                queue_entry.save(update_fields=["queue_status", "updated_at"])

        appointment.refresh_from_db()
        return Response(AppointmentSerializer(appointment).data)

    @action(detail=False, methods=["get"])
    def available_slots(self, request):
        """Compute available appointment slots for ?doctor=<uuid>&date=YYYY-MM-DD."""
        doctor_id = request.query_params.get("doctor")
        date_str = request.query_params.get("date")
        if not doctor_id or not date_str:
            return Response({"detail": "Query params 'doctor' and 'date' are required."}, status=400)
        try:
            target_date = date.fromisoformat(date_str)
        except ValueError:
            return Response({"detail": "Invalid date format; expected YYYY-MM-DD."}, status=400)
        doctor = Doctor.objects.filter(pk=doctor_id, is_active=True).first()
        if not doctor:
            return Response({"detail": "Doctor not found."}, status=404)
        return Response(compute_available_slots(doctor, target_date))


class AppointmentQueueViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Live appointment queue token management."""

    queryset = AppointmentQueue.objects.select_related(
        "appointment", "appointment__patient", "appointment__doctor", "hospital"
    ).all()
    serializer_class = AppointmentQueueSerializer
    allowed_roles = FRONT_DESK_ROLES
    read_roles = FRONT_DESK_ROLES
    search_fields = ["appointment__appointment_number", "token_number"]
    filterset_fields = ["queue_status", "appointment__doctor", "appointment__scheduled_date", "hospital"]
    ordering_fields = ["priority_score", "token_number", "called_at", "created_at"]

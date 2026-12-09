"""ViewSets for Doctor profiles, Schedules, and Doctor Dashboard portal summary."""
from __future__ import annotations

from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import ADMIN_ROLES, ROLE_DOCTOR
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.doctors.models import Doctor, DoctorSchedule
from apps.doctors.serializers import DoctorScheduleSerializer, DoctorSerializer


class DoctorViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD and Doctor Dashboard portal summary scoped to the active hospital."""

    queryset = (
        Doctor.objects.select_related("user", "department", "hospital")
        .prefetch_related("schedules")
        .all()
    )
    serializer_class = DoctorSerializer
    allowed_roles = ADMIN_ROLES | {ROLE_DOCTOR}
    read_roles = None
    search_fields = [
        "user__first_name",
        "user__last_name",
        "user__email",
        "license_number",
        "specialization",
        "qualification",
    ]
    filterset_fields = ["department", "availability_status", "specialization", "hospital"]
    ordering_fields = ["experience_years", "consultation_fee", "created_at"]

    @action(detail=False, methods=["get"], url_path="portal_summary")
    def portal_summary(self, request):
        """Return today's appointments, OPD, IPD, ER, and schedule summary for the doctor."""
        from apps.appointments.models import Appointment
        from apps.emergency.models import EmergencyVisit
        from apps.ipd.models import IPDAdmission
        from apps.opd.models import OPDVisit

        qs = self.get_queryset()
        doctor_id = request.query_params.get("doctor") or request.query_params.get("doctor_id")
        if doctor_id:
            doctor = qs.filter(id=doctor_id).first()
        else:
            doctor = qs.filter(user=request.user).first()

        if doctor is None:
            return Response(
                {"detail": "Doctor profile not found for this user or hospital."},
                status=status.HTTP_404_NOT_FOUND,
            )

        today = timezone.localdate()
        todays_appointments = Appointment.objects.filter(
            hospital_id=doctor.hospital_id,
            doctor=doctor,
            scheduled_date=today,
            is_active=True,
        )
        opd_visits = OPDVisit.objects.filter(
            hospital_id=doctor.hospital_id,
            doctor=doctor,
            is_active=True,
        )
        ipd_admissions = IPDAdmission.objects.filter(
            hospital_id=doctor.hospital_id,
            attending_doctor=doctor,
            is_active=True,
        ).exclude(status="DISCHARGED")
        er_visits = EmergencyVisit.objects.filter(
            hospital_id=doctor.hospital_id,
            assigned_doctor=doctor,
            is_active=True,
            status__in=["TRIAGED", "IN_TREATMENT"],
        )

        return Response(
            {
                "doctor": DoctorSerializer(doctor).data,
                "date": str(today),
                "appointments_today": {
                    "total": todays_appointments.exclude(status="CANCELLED").count(),
                    "scheduled": todays_appointments.filter(status="SCHEDULED").count(),
                    "checked_in": todays_appointments.filter(status="CHECKED_IN").count(),
                    "in_progress": todays_appointments.filter(status="IN_PROGRESS").count(),
                    "completed": todays_appointments.filter(status="COMPLETED").count(),
                },
                "opd_queue_count": opd_visits.filter(
                    status__in=["REGISTERED", "WAITING", "IN_CONSULTATION"]
                ).count(),
                "active_ipd_patients": ipd_admissions.count(),
                "active_emergency_cases": er_visits.count(),
                "schedules_today": DoctorScheduleSerializer(
                    doctor.schedules.filter(day_of_week=today.weekday(), is_active=True),
                    many=True,
                ).data,
            }
        )


class DoctorScheduleViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Weekly availability schedules for doctors."""

    queryset = DoctorSchedule.objects.select_related("doctor", "doctor__user", "hospital").all()
    serializer_class = DoctorScheduleSerializer
    allowed_roles = ADMIN_ROLES | {ROLE_DOCTOR}
    read_roles = None
    search_fields = ["doctor__user__first_name", "doctor__user__last_name", "room_number"]
    filterset_fields = ["doctor", "day_of_week", "hospital"]
    ordering_fields = ["day_of_week", "start_time", "created_at"]

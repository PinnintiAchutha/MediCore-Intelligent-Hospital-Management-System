"""ViewSets for HR Staff Profiles, Shifts, Attendance, Payroll Runs, and Payslips."""
from __future__ import annotations

from decimal import Decimal

from common.exceptions import BusinessRuleViolation
from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import (
    CLINICAL_ROLES,
    FRONT_DESK_ROLES,
    HR_ROLES,
    LAB_RADIOLOGY_ROLES,
    PHARMACY_ROLES,
    ROLE_ACCOUNTANT,
    user_has_role,
)
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.hr.models import (
    AttendanceRecord,
    PayrollRun,
    Payslip,
    ShiftSchedule,
    StaffProfile,
)
from apps.hr.serializers import (
    AttendanceRecordSerializer,
    PayrollRunSerializer,
    PayslipSerializer,
    ShiftScheduleSerializer,
    StaffProfileSerializer,
)
from apps.hr.services import generate_payslip_pdf_bytes

STAFF_READ_ROLES = HR_ROLES | CLINICAL_ROLES | FRONT_DESK_ROLES | PHARMACY_ROLES | LAB_RADIOLOGY_ROLES | {ROLE_ACCOUNTANT}

STANDARD_WORKING_DAYS = Decimal("22.00")
STANDARD_DAILY_HOURS = Decimal("8.00")
OVERTIME_MULTIPLIER = Decimal("1.50")
TAX_RATE = Decimal("0.10")


class StaffProfileViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD for hospital staff profiles."""

    queryset = StaffProfile.objects.select_related("hospital", "user", "department").all()
    serializer_class = StaffProfileSerializer
    allowed_roles = HR_ROLES
    read_roles = HR_ROLES
    search_fields = ["employee_code", "designation", "user__first_name", "user__last_name", "user__email"]
    filterset_fields = ["department", "employment_type", "hospital"]
    ordering_fields = ["employee_code", "join_date", "base_salary", "created_at"]


class ShiftScheduleViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD for staff shift schedules."""

    queryset = ShiftSchedule.objects.select_related("hospital", "staff", "staff__user").all()
    serializer_class = ShiftScheduleSerializer
    allowed_roles = HR_ROLES
    read_roles = STAFF_READ_ROLES
    search_fields = ["staff__employee_code", "ward_or_dept", "staff__user__email"]
    filterset_fields = ["staff", "shift_name", "shift_date", "hospital"]
    ordering_fields = ["shift_date", "start_time", "created_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        if not user_has_role(self.request.user, HR_ROLES):
            return qs.filter(staff__user=self.request.user)
        return qs

    @action(detail=True, methods=["get"])
    def download_payslip(self, request, pk=None):
        """Download employee payslip as a PDF statement."""
        payslip = self.get_object()
        pdf_bytes = generate_payslip_pdf_bytes(payslip)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'inline; filename="payslip-{payslip.staff.employee_code}.pdf"'
        return response

    def perform_create(self, serializer):
        staff = serializer.validated_data["staff"]
        serializer.save(hospital_id=staff.hospital_id)


class AttendanceRecordViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD for daily staff attendance records."""

    queryset = AttendanceRecord.objects.select_related("hospital", "staff", "staff__user").all()
    serializer_class = AttendanceRecordSerializer
    allowed_roles = HR_ROLES
    read_roles = STAFF_READ_ROLES
    search_fields = ["staff__employee_code", "staff__user__email"]
    filterset_fields = ["staff", "date", "status", "hospital"]
    ordering_fields = ["date", "hours_worked", "created_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        if not user_has_role(self.request.user, HR_ROLES):
            return qs.filter(staff__user=self.request.user)
        return qs

    @action(detail=True, methods=["get"])
    def download_payslip(self, request, pk=None):
        """Download employee payslip as a PDF statement."""
        payslip = self.get_object()
        pdf_bytes = generate_payslip_pdf_bytes(payslip)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'inline; filename="payslip-{payslip.staff.employee_code}.pdf"'
        return response

    def perform_create(self, serializer):
        staff = serializer.validated_data["staff"]
        serializer.save(hospital_id=staff.hospital_id)


class PayrollRunViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD and payroll processing/disbursement actions."""

    queryset = (
        PayrollRun.objects.select_related("hospital", "processed_by")
        .prefetch_related("payslips", "payslips__staff", "payslips__staff__user")
        .all()
    )
    serializer_class = PayrollRunSerializer
    allowed_roles = HR_ROLES
    read_roles = HR_ROLES
    search_fields = ["status"]
    filterset_fields = ["payroll_month", "payroll_year", "status", "hospital"]
    ordering_fields = ["payroll_year", "payroll_month", "created_at", "total_net"]

    @action(detail=True, methods=["post"], url_path="generate_payslips")
    @transaction.atomic
    def generate_payslips(self, request, pk=None):
        payroll_run = PayrollRun.objects.select_for_update().get(pk=self.get_object().pk)
        if payroll_run.status in {"APPROVED", "PAID"}:
            raise BusinessRuleViolation(
                f"Cannot regenerate payslips for a payroll run in status {payroll_run.status}."
            )

        staff_qs = StaffProfile.objects.filter(
            hospital_id=payroll_run.hospital_id,
            is_active=True,
        ).select_related("user")

        total_gross = Decimal("0.00")
        total_deductions = Decimal("0.00")
        total_net = Decimal("0.00")

        for staff in staff_qs:
            records = AttendanceRecord.objects.filter(
                staff=staff,
                is_active=True,
                date__year=payroll_run.payroll_year,
                date__month=payroll_run.payroll_month,
            )

            absent_days = Decimal("0.00")
            half_days = Decimal("0.00")
            overtime_hours = Decimal("0.00")

            for rec in records:
                if rec.status == "ABSENT":
                    absent_days += Decimal("1.00")
                elif rec.status == "HALF_DAY":
                    half_days += Decimal("1.00")
                if rec.hours_worked and rec.hours_worked > STANDARD_DAILY_HOURS:
                    overtime_hours += rec.hours_worked - STANDARD_DAILY_HOURS

            basic_salary = Decimal(staff.base_salary or Decimal("0.00")).quantize(Decimal("0.01"))
            daily_rate = basic_salary / STANDARD_WORKING_DAYS
            hourly_rate = daily_rate / STANDARD_DAILY_HOURS

            allowances = Decimal("0.00")
            overtime_pay = (overtime_hours * hourly_rate * OVERTIME_MULTIPLIER).quantize(Decimal("0.01"))
            absence_deduction = (
                (absent_days * daily_rate) + (half_days * daily_rate * Decimal("0.50"))
            ).quantize(Decimal("0.01"))

            gross_pay = max(Decimal("0.00"), basic_salary + allowances + overtime_pay - absence_deduction)
            tax = (gross_pay * TAX_RATE).quantize(Decimal("0.01"))
            net_salary = max(Decimal("0.00"), gross_pay - tax).quantize(Decimal("0.01"))

            Payslip.objects.update_or_create(
                payroll_run=payroll_run,
                staff=staff,
                defaults={
                    "hospital_id": payroll_run.hospital_id,
                    "basic_salary": basic_salary,
                    "allowances": allowances,
                    "overtime_pay": overtime_pay,
                    "deductions": absence_deduction,
                    "tax": tax,
                    "net_salary": net_salary,
                    "paid_status": "PENDING",
                    "is_active": True,
                },
            )

            total_gross += (basic_salary + allowances + overtime_pay).quantize(Decimal("0.01"))
            total_deductions += (absence_deduction + tax).quantize(Decimal("0.01"))
            total_net += net_salary

        payroll_run.total_gross = total_gross.quantize(Decimal("0.01"))
        payroll_run.total_deductions = total_deductions.quantize(Decimal("0.01"))
        payroll_run.total_net = total_net.quantize(Decimal("0.01"))
        payroll_run.status = "PROCESSED"
        payroll_run.processed_by = request.user
        payroll_run.processed_at = timezone.now()
        payroll_run.save(
            update_fields=[
                "total_gross",
                "total_deductions",
                "total_net",
                "status",
                "processed_by",
                "processed_at",
                "updated_at",
            ]
        )

        return Response(PayrollRunSerializer(payroll_run).data)

    @action(detail=True, methods=["post"], url_path="approve_and_pay")
    @transaction.atomic
    def approve_and_pay(self, request, pk=None):
        payroll_run = PayrollRun.objects.select_for_update().get(pk=self.get_object().pk)
        if payroll_run.status == "PAID":
            raise BusinessRuleViolation("Payroll run is already paid.")
        if payroll_run.status not in {"PROCESSED", "APPROVED"}:
            raise BusinessRuleViolation(
                f"Payroll run must be PROCESSED or APPROVED before payment (current: {payroll_run.status})."
            )
        payslips_qs = payroll_run.payslips.filter(is_active=True)
        if not payslips_qs.exists():
            raise BusinessRuleViolation("No payslips generated for this payroll run.")

        payslips_qs.update(paid_status="PAID")
        payroll_run.status = "PAID"
        if not payroll_run.processed_by_id:
            payroll_run.processed_by = request.user
        if not payroll_run.processed_at:
            payroll_run.processed_at = timezone.now()
        payroll_run.save(update_fields=["status", "processed_by", "processed_at", "updated_at"])

        return Response(PayrollRunSerializer(payroll_run).data)


class PayslipViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD / read access for individual staff payslips."""

    queryset = Payslip.objects.select_related(
        "hospital",
        "payroll_run",
        "staff",
        "staff__user",
    ).all()
    serializer_class = PayslipSerializer
    allowed_roles = HR_ROLES
    read_roles = STAFF_READ_ROLES
    search_fields = ["staff__employee_code", "staff__user__email"]
    filterset_fields = ["payroll_run", "staff", "paid_status", "hospital"]
    ordering_fields = ["net_salary", "created_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        if not user_has_role(self.request.user, HR_ROLES):
            return qs.filter(staff__user=self.request.user)
        return qs

    @action(detail=True, methods=["get"])
    def download_payslip(self, request, pk=None):
        """Download employee payslip as a PDF statement."""
        payslip = self.get_object()
        pdf_bytes = generate_payslip_pdf_bytes(payslip)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'inline; filename="payslip-{payslip.staff.employee_code}.pdf"'
        return response

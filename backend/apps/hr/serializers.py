"""Serializers for HR Staff Profiles, Shifts, Attendance, Payroll Runs, and Payslips."""
from __future__ import annotations

from decimal import Decimal

from common.encryption import encrypt_value, mask_sensitive
from rest_framework import serializers

from apps.hr.models import (
    AttendanceRecord,
    PayrollRun,
    Payslip,
    ShiftSchedule,
    StaffProfile,
)


class StaffProfileSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    user_name = serializers.SerializerMethodField()
    department_name = serializers.CharField(source="department.name", read_only=True, default="")
    bank_account = serializers.CharField(write_only=True, required=False, allow_blank=True)
    bank_account_masked = serializers.SerializerMethodField()

    class Meta:
        model = StaffProfile
        fields = [
            "id",
            "hospital",
            "user",
            "user_email",
            "user_name",
            "department",
            "department_name",
            "employee_code",
            "designation",
            "employment_type",
            "join_date",
            "base_salary",
            "bank_account",
            "bank_account_encrypted",
            "bank_account_masked",
            "emergency_contact",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]
        extra_kwargs = {
            "bank_account_encrypted": {"write_only": True, "required": False},
        }

    def get_user_name(self, obj: StaffProfile) -> str:
        return obj.user.get_full_name() or obj.user.email

    def get_bank_account_masked(self, obj: StaffProfile) -> str:
        return mask_sensitive(obj.bank_account_encrypted)

    def validate_base_salary(self, value: Decimal) -> Decimal:
        if value < 0:
            raise serializers.ValidationError("Base salary cannot be negative.")
        return value

    def create(self, validated_data):
        raw_bank = validated_data.pop("bank_account", None)
        if raw_bank is not None:
            validated_data["bank_account_encrypted"] = encrypt_value(raw_bank)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        raw_bank = validated_data.pop("bank_account", None)
        if raw_bank is not None:
            validated_data["bank_account_encrypted"] = encrypt_value(raw_bank)
        return super().update(instance, validated_data)


class ShiftScheduleSerializer(serializers.ModelSerializer):
    staff_code = serializers.CharField(source="staff.employee_code", read_only=True)
    staff_name = serializers.SerializerMethodField()

    class Meta:
        model = ShiftSchedule
        fields = [
            "id",
            "hospital",
            "staff",
            "staff_code",
            "staff_name",
            "shift_name",
            "shift_date",
            "start_time",
            "end_time",
            "ward_or_dept",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]

    def get_staff_name(self, obj: ShiftSchedule) -> str:
        return obj.staff.user.get_full_name() or obj.staff.user.email


class AttendanceRecordSerializer(serializers.ModelSerializer):
    staff_code = serializers.CharField(source="staff.employee_code", read_only=True)
    staff_name = serializers.SerializerMethodField()

    class Meta:
        model = AttendanceRecord
        fields = [
            "id",
            "hospital",
            "staff",
            "staff_code",
            "staff_name",
            "date",
            "check_in",
            "check_out",
            "status",
            "hours_worked",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]

    def get_staff_name(self, obj: AttendanceRecord) -> str:
        return obj.staff.user.get_full_name() or obj.staff.user.email

    def validate(self, attrs):
        check_in = attrs.get("check_in", getattr(self.instance, "check_in", None))
        check_out = attrs.get("check_out", getattr(self.instance, "check_out", None))
        if check_in and check_out and check_out < check_in:
            raise serializers.ValidationError({"check_out": "check_out must be after check_in."})
        hours_worked = attrs.get("hours_worked")
        if hours_worked is not None and hours_worked < 0:
            raise serializers.ValidationError({"hours_worked": "hours_worked cannot be negative."})
        return attrs


class PayslipSerializer(serializers.ModelSerializer):
    staff_code = serializers.CharField(source="staff.employee_code", read_only=True)
    staff_name = serializers.SerializerMethodField()
    payroll_month = serializers.IntegerField(source="payroll_run.payroll_month", read_only=True)
    payroll_year = serializers.IntegerField(source="payroll_run.payroll_year", read_only=True)

    class Meta:
        model = Payslip
        fields = [
            "id",
            "hospital",
            "payroll_run",
            "payroll_month",
            "payroll_year",
            "staff",
            "staff_code",
            "staff_name",
            "basic_salary",
            "allowances",
            "overtime_pay",
            "deductions",
            "tax",
            "net_salary",
            "paid_status",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]

    def get_staff_name(self, obj: Payslip) -> str:
        return obj.staff.user.get_full_name() or obj.staff.user.email


class PayrollRunSerializer(serializers.ModelSerializer):
    processed_by_name = serializers.SerializerMethodField()
    payslip_count = serializers.SerializerMethodField()
    payslips = serializers.SerializerMethodField()

    class Meta:
        model = PayrollRun
        fields = [
            "id",
            "hospital",
            "payroll_month",
            "payroll_year",
            "status",
            "total_gross",
            "total_deductions",
            "total_net",
            "processed_by",
            "processed_by_name",
            "processed_at",
            "payslip_count",
            "payslips",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "total_gross",
            "total_deductions",
            "total_net",
            "processed_by",
            "processed_at",
            "created_at",
            "updated_at",
        ]

    def get_processed_by_name(self, obj: PayrollRun) -> str:
        if not obj.processed_by_id:
            return ""
        return obj.processed_by.get_full_name() or obj.processed_by.email

    def get_payslip_count(self, obj: PayrollRun) -> int:
        return obj.payslips.filter(is_active=True).count()

    def get_payslips(self, obj: PayrollRun):
        return PayslipSerializer(obj.payslips.filter(is_active=True), many=True).data

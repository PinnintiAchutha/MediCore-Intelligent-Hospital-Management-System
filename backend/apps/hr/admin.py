"""Django Admin configuration for hr models."""
from __future__ import annotations

from django.contrib import admin

from apps.hr.models import (
    AttendanceRecord,
    PayrollRun,
    Payslip,
    ShiftSchedule,
    StaffProfile,
)


@admin.register(StaffProfile)
class StaffProfileAdmin(admin.ModelAdmin):
    list_display = (
        "employee_code",
        "user",
        "department",
        "designation",
        "employment_type",
        "join_date",
        "base_salary",
        "hospital",
        "is_active",
    )
    list_filter = ("employment_type", "department", "hospital", "is_active")
    search_fields = ("employee_code", "designation", "user__email", "user__first_name", "user__last_name")
    ordering = ("employee_code",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(ShiftSchedule)
class ShiftScheduleAdmin(admin.ModelAdmin):
    list_display = ("staff", "shift_name", "shift_date", "start_time", "end_time", "ward_or_dept", "hospital")
    list_filter = ("shift_name", "shift_date", "hospital", "is_active")
    search_fields = ("staff__employee_code", "ward_or_dept")
    ordering = ("-shift_date", "start_time")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ("staff", "date", "status", "check_in", "check_out", "hours_worked", "hospital")
    list_filter = ("status", "date", "hospital", "is_active")
    search_fields = ("staff__employee_code", "staff__user__email")
    ordering = ("-date",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(PayrollRun)
class PayrollRunAdmin(admin.ModelAdmin):
    list_display = (
        "payroll_year",
        "payroll_month",
        "hospital",
        "status",
        "total_gross",
        "total_deductions",
        "total_net",
        "processed_at",
    )
    list_filter = ("status", "payroll_year", "payroll_month", "hospital", "is_active")
    search_fields = ("hospital__code", "hospital__name")
    ordering = ("-payroll_year", "-payroll_month")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(Payslip)
class PayslipAdmin(admin.ModelAdmin):
    list_display = ("staff", "payroll_run", "basic_salary", "allowances", "deductions", "net_salary", "paid_status")
    list_filter = ("paid_status", "hospital", "is_active")
    search_fields = ("staff__employee_code", "staff__user__email")
    ordering = ("-created_at",)
    readonly_fields = ("id", "created_at", "updated_at")

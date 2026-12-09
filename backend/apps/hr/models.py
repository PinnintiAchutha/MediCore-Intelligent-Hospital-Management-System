"""Models for HR Staff Profiles, Shifts, Attendance, Payroll Runs, and Payslips."""
from __future__ import annotations

from decimal import Decimal

from common.encryption import decrypt_value, encrypt_value, mask_sensitive
from common.models import HospitalScopedModel
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class StaffProfile(HospitalScopedModel):
    """Employee profile linked to an authentication User and hospital department."""

    EMPLOYMENT_TYPES = [
        ("FULL_TIME", "Full Time"),
        ("PART_TIME", "Part Time"),
        ("CONTRACT", "Contract"),
        ("VISITING", "Visiting"),
    ]

    user = models.OneToOneField(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="staff_profile",
    )
    department = models.ForeignKey(
        "hospitals.Department",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="staff_members",
    )
    employee_code = models.CharField(max_length=40, db_index=True)
    designation = models.CharField(max_length=120)
    employment_type = models.CharField(max_length=20, choices=EMPLOYMENT_TYPES, default="FULL_TIME")
    join_date = models.DateField()
    base_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    bank_account_encrypted = models.TextField(blank=True)
    emergency_contact = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "medicore_staff_profiles"
        unique_together = [("hospital", "employee_code")]
        ordering = ["employee_code"]

    def __str__(self) -> str:
        name = self.user.get_full_name() or self.user.email
        return f"{self.employee_code} - {name}"

    def set_bank_account(self, raw_account: str | None) -> None:
        self.bank_account_encrypted = encrypt_value(raw_account)

    def get_bank_account(self) -> str:
        return decrypt_value(self.bank_account_encrypted)

    def get_masked_bank_account(self) -> str:
        return mask_sensitive(self.bank_account_encrypted)

    def clean(self) -> None:
        if self.base_salary < 0:
            raise ValidationError("Base salary cannot be negative.")

    def save(self, *args, **kwargs):
        if self.bank_account_encrypted and not self.bank_account_encrypted.startswith("enc::"):
            self.bank_account_encrypted = encrypt_value(self.bank_account_encrypted)
        super().save(*args, **kwargs)


class ShiftSchedule(HospitalScopedModel):
    """Scheduled work shift assigned to a staff member."""

    SHIFT_NAMES = [
        ("MORNING", "Morning"),
        ("EVENING", "Evening"),
        ("NIGHT", "Night"),
        ("ON_CALL", "On Call"),
    ]

    staff = models.ForeignKey(
        StaffProfile,
        on_delete=models.CASCADE,
        related_name="shifts",
    )
    shift_name = models.CharField(max_length=20, choices=SHIFT_NAMES, default="MORNING")
    shift_date = models.DateField(db_index=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    ward_or_dept = models.CharField(max_length=120, blank=True)

    class Meta:
        db_table = "medicore_shift_schedules"
        ordering = ["-shift_date", "start_time"]

    def __str__(self) -> str:
        return f"{self.staff.employee_code} - {self.shift_date} ({self.shift_name})"

    def save(self, *args, **kwargs):
        if self.hospital_id is None and self.staff_id:
            self.hospital_id = self.staff.hospital_id
        super().save(*args, **kwargs)


class AttendanceRecord(HospitalScopedModel):
    """Daily attendance log for a staff member."""

    STATUS_CHOICES = [
        ("PRESENT", "Present"),
        ("ABSENT", "Absent"),
        ("LATE", "Late"),
        ("LEAVE", "Leave"),
        ("HALF_DAY", "Half Day"),
    ]

    staff = models.ForeignKey(
        StaffProfile,
        on_delete=models.CASCADE,
        related_name="attendance_records",
    )
    date = models.DateField(db_index=True)
    check_in = models.DateTimeField(null=True, blank=True)
    check_out = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PRESENT", db_index=True)
    hours_worked = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        db_table = "medicore_attendance_records"
        unique_together = [("staff", "date")]
        ordering = ["-date"]

    def __str__(self) -> str:
        return f"{self.staff.employee_code} @ {self.date}: {self.status}"

    def clean(self) -> None:
        if self.check_in and self.check_out and self.check_out < self.check_in:
            raise ValidationError("check_out must be after check_in.")
        if self.hours_worked < 0:
            raise ValidationError("hours_worked cannot be negative.")

    def save(self, *args, **kwargs):
        if self.hospital_id is None and self.staff_id:
            self.hospital_id = self.staff.hospital_id
        if self.check_in and self.check_out and self.check_out > self.check_in and not self.hours_worked:
            delta_hours = Decimal(str((self.check_out - self.check_in).total_seconds() / 3600.0))
            self.hours_worked = delta_hours.quantize(Decimal("0.01"))
        super().save(*args, **kwargs)


class PayrollRun(HospitalScopedModel):
    """Monthly payroll batch for a hospital."""

    STATUS_CHOICES = [
        ("DRAFT", "Draft"),
        ("PROCESSED", "Processed"),
        ("APPROVED", "Approved"),
        ("PAID", "Paid"),
    ]

    payroll_month = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(12)],
    )
    payroll_year = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(2000), MaxValueValidator(2100)],
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="DRAFT", db_index=True)
    total_gross = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    total_deductions = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    total_net = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="processed_payroll_runs",
    )
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "medicore_payroll_runs"
        unique_together = [("hospital", "payroll_month", "payroll_year")]
        ordering = ["-payroll_year", "-payroll_month"]

    def __str__(self) -> str:
        return f"Payroll {self.payroll_year}-{self.payroll_month:02d} ({self.status})"


class Payslip(HospitalScopedModel):
    """Individual staff payslip generated under a payroll run."""

    PAID_STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("PAID", "Paid"),
    ]

    payroll_run = models.ForeignKey(
        PayrollRun,
        on_delete=models.CASCADE,
        related_name="payslips",
    )
    staff = models.ForeignKey(
        StaffProfile,
        on_delete=models.PROTECT,
        related_name="payslips",
    )
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    allowances = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    overtime_pay = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    deductions = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    tax = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    net_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    paid_status = models.CharField(max_length=20, choices=PAID_STATUS_CHOICES, default="PENDING", db_index=True)

    class Meta:
        db_table = "medicore_payslips"
        unique_together = [("payroll_run", "staff")]
        ordering = ["-payroll_run__payroll_year", "-payroll_run__payroll_month", "staff__employee_code"]

    def __str__(self) -> str:
        return f"{self.staff.employee_code} - {self.payroll_run.payroll_year}-{self.payroll_run.payroll_month:02d}"

    def save(self, *args, **kwargs):
        if self.hospital_id is None and self.payroll_run_id:
            self.hospital_id = self.payroll_run.hospital_id
        super().save(*args, **kwargs)

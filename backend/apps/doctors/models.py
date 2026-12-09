"""Doctor profile and weekly schedule models."""
from __future__ import annotations

from common.models import HospitalScopedModel
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Doctor(HospitalScopedModel):
    """Medical practitioner profile scoped to a hospital and department."""

    AVAILABILITY_STATUS_CHOICES = [
        ("AVAILABLE", "Available"),
        ("IN_SURGERY", "In Surgery"),
        ("ON_LEAVE", "On Leave"),
        ("OFF_DUTY", "Off Duty"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="doctor_profile",
    )
    department = models.ForeignKey(
        "hospitals.Department",
        on_delete=models.PROTECT,
        related_name="doctors",
    )
    license_number = models.CharField(max_length=80, unique=True, db_index=True)
    specialization = models.CharField(max_length=150, db_index=True)
    qualification = models.CharField(max_length=200)
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    experience_years = models.PositiveIntegerField(default=0)
    availability_status = models.CharField(
        max_length=24,
        choices=AVAILABILITY_STATUS_CHOICES,
        default="AVAILABLE",
        db_index=True,
    )
    max_daily_appointments = models.PositiveIntegerField(default=30)
    bio = models.TextField(blank=True)

    class Meta:
        db_table = "medicore_doctors"
        ordering = ["user__first_name", "user__last_name"]

    def __str__(self) -> str:
        full_name = self.user.get_full_name() or self.user.email
        return f"Dr. {full_name} ({self.specialization})"


class DoctorSchedule(HospitalScopedModel):
    """Recurring weekly consultation schedule slot for a doctor."""

    DAY_OF_WEEK_CHOICES = [
        (0, "Monday"),
        (1, "Tuesday"),
        (2, "Wednesday"),
        (3, "Thursday"),
        (4, "Friday"),
        (5, "Saturday"),
        (6, "Sunday"),
    ]

    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name="schedules",
    )
    day_of_week = models.PositiveSmallIntegerField(
        choices=DAY_OF_WEEK_CHOICES,
        validators=[MinValueValidator(0), MaxValueValidator(6)],
        db_index=True,
    )
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_duration_minutes = models.PositiveIntegerField(
        default=15,
        validators=[MinValueValidator(5), MaxValueValidator(240)],
    )
    room_number = models.CharField(max_length=40, blank=True)

    class Meta:
        db_table = "medicore_doctor_schedules"
        ordering = ["day_of_week", "start_time"]

    def clean(self) -> None:
        super().clean()
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise ValidationError({"end_time": "Schedule end_time must be after start_time."})

    def __str__(self) -> str:
        return f"{self.doctor} - {self.get_day_of_week_display()} {self.start_time}-{self.end_time}"

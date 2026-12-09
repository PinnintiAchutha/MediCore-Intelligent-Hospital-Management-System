"""Models for Report Snapshots and AI Forecast Runs."""
from __future__ import annotations

from common.models import HospitalScopedModel
from django.conf import settings
from django.db import models
from django.utils import timezone


class ReportSnapshot(HospitalScopedModel):
    """Persisted point-in-time administrative, clinical, or financial report summary."""

    REPORT_TYPES = [
        ("EXECUTIVE", "Executive Summary"),
        ("CLINICAL", "Clinical Operations"),
        ("FINANCIAL", "Financial & Billing"),
        ("OPERATIONAL", "Bed & Ward Operations"),
        ("INVENTORY", "Pharmacy & Inventory"),
        ("HR", "Human Resources & Payroll"),
        ("SECURITY", "Audit & Security"),
        ("CUSTOM", "Custom Report"),
    ]

    report_type = models.CharField(
        max_length=32,
        choices=REPORT_TYPES,
        default="EXECUTIVE",
        db_index=True,
    )
    title = models.CharField(max_length=200)
    parameters_json = models.JSONField(default=dict, blank=True)
    summary_json = models.JSONField(default=dict, blank=True)
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="report_snapshots",
    )
    generated_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = "medicore_report_snapshots"
        ordering = ["-generated_at", "-created_at"]

    def __str__(self) -> str:
        return f"[{self.report_type}] {self.title}"


class AIForecastRun(HospitalScopedModel):
    """Audit and history record of AI/ML forecast and prediction invocations."""

    model_name = models.CharField(max_length=120, db_index=True)
    input_summary_json = models.JSONField(default=dict, blank=True)
    prediction_output_json = models.JSONField(default=dict, blank=True)
    accuracy_metrics_json = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_forecast_runs",
    )

    class Meta:
        db_table = "medicore_ai_forecast_runs"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.model_name} @ {self.created_at:%Y-%m-%d %H:%M}"

"""Models for Nursing Care Plans, Medication Administration (MAR), and Shift Handovers."""
from __future__ import annotations

from common.models import HospitalScopedModel
from django.conf import settings
from django.db import models


class NursingCarePlan(HospitalScopedModel):
    """Individualized nursing care plan for an inpatient or clinic patient."""

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        REVISED = "REVISED", "Revised"

    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="nursing_care_plans",
    )
    admission = models.ForeignKey(
        "ipd.IPDAdmission",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="nursing_care_plans",
    )
    nurse = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="nursing_care_plans",
    )
    care_diagnosis = models.TextField()
    goals = models.TextField()
    interventions = models.TextField()
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )

    class Meta:
        db_table = "medicore_nursing_care_plans"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"CarePlan({self.patient_id}) - {self.status}"


class MedicationAdministration(HospitalScopedModel):
    """Medication Administration Record (MAR) tracking scheduled and given doses."""

    class Route(models.TextChoices):
        ORAL = "ORAL", "Oral"
        IV = "IV", "Intravenous"
        IM = "IM", "Intramuscular"
        SC = "SC", "Subcutaneous"
        TOPICAL = "TOPICAL", "Topical"
        INHALED = "INHALED", "Inhaled"

    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        ADMINISTERED = "ADMINISTERED", "Administered"
        HELD = "HELD", "Held"
        REFUSED = "REFUSED", "Refused"
        MISSED = "MISSED", "Missed"

    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="medication_administrations",
    )
    admission = models.ForeignKey(
        "ipd.IPDAdmission",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="medication_administrations",
    )
    prescription_item = models.ForeignKey(
        "pharmacy.PrescriptionItem",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="medication_administrations",
    )
    medicine_name = models.CharField(max_length=200)
    dose = models.CharField(max_length=100)
    route = models.CharField(
        max_length=24,
        choices=Route.choices,
        default=Route.ORAL,
    )
    scheduled_time = models.DateTimeField(db_index=True)
    administered_time = models.DateTimeField(null=True, blank=True)
    administered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="administered_medications",
    )
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.SCHEDULED,
        db_index=True,
    )
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "medicore_medication_administrations"
        ordering = ["scheduled_time"]

    def __str__(self) -> str:
        return f"{self.medicine_name} ({self.dose}) - {self.status}"


class NursingShiftHandover(HospitalScopedModel):
    """Structured nurse-to-nurse shift handover report per ward."""

    class ShiftType(models.TextChoices):
        MORNING = "MORNING", "Morning"
        EVENING = "EVENING", "Evening"
        NIGHT = "NIGHT", "Night"

    ward = models.ForeignKey(
        "wards.Ward",
        on_delete=models.CASCADE,
        related_name="shift_handovers",
    )
    outgoing_nurse = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="outgoing_handovers",
    )
    incoming_nurse = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incoming_handovers",
    )
    shift_date = models.DateField(db_index=True)
    shift_type = models.CharField(
        max_length=24,
        choices=ShiftType.choices,
        db_index=True,
    )
    patient_summary_json = models.JSONField(default=dict, blank=True)
    critical_alerts = models.TextField(blank=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "medicore_nursing_shift_handovers"
        ordering = ["-shift_date", "-created_at"]

    def __str__(self) -> str:
        return f"{self.ward.code} {self.shift_date} ({self.shift_type})"

"""Models for Electronic Medical Records: MedicalRecord, VitalSign, Allergy, Diagnosis, ClinicalNote."""
from __future__ import annotations

import uuid
from decimal import Decimal

from common.models import HospitalScopedModel
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def _generate_record_number(prefix: str) -> str:
    stamp = timezone.now().strftime("%Y%m%d")
    return f"{prefix}-{stamp}-{uuid.uuid4().hex[:6].upper()}"


class MedicalRecord(HospitalScopedModel):
    """Master longitudinal electronic medical record for a patient."""

    patient = models.OneToOneField(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="medical_record",
    )
    record_number = models.CharField(max_length=40, unique=True, db_index=True, blank=True)
    primary_complaint = models.TextField(blank=True)
    summary = models.TextField(blank=True)
    past_medical_history = models.TextField(blank=True)
    family_history = models.TextField(blank=True)
    social_history = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_medical_records",
    )

    class Meta:
        db_table = "medicore_medical_records"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.record_number} - {self.patient.full_name}"

    def save(self, *args, **kwargs):
        if not self.hospital_id and self.patient_id:
            self.hospital_id = self.patient.hospital_id
        if not self.record_number:
            candidate = _generate_record_number("EMR")
            while MedicalRecord.objects.filter(record_number=candidate).exists():
                candidate = _generate_record_number("EMR")
            self.record_number = candidate
        super().save(*args, **kwargs)


class VitalSign(HospitalScopedModel):
    """Patient vital signs observation with automatic BMI calculation and abnormality flagging."""

    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="vital_signs",
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_vitals",
    )
    temperature_c = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    heart_rate_bpm = models.PositiveIntegerField(null=True, blank=True)
    systolic_bp = models.PositiveIntegerField(null=True, blank=True)
    diastolic_bp = models.PositiveIntegerField(null=True, blank=True)
    respiratory_rate = models.PositiveIntegerField(null=True, blank=True)
    spo2_pct = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    weight_kg = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    height_cm = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    bmi = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    pain_score = models.PositiveSmallIntegerField(null=True, blank=True)
    recorded_at = models.DateTimeField(default=timezone.now, db_index=True)
    is_abnormal = models.BooleanField(default=False, db_index=True)

    class Meta:
        db_table = "medicore_vital_signs"
        ordering = ["-recorded_at", "-created_at"]

    def __str__(self) -> str:
        return f"Vitals {self.patient.mrn} @ {self.recorded_at:%Y-%m-%d %H:%M}"

    def clean(self) -> None:
        if self.pain_score is not None and not (0 <= self.pain_score <= 10):
            raise ValidationError({"pain_score": "Pain score must be between 0 and 10."})
        if self.spo2_pct is not None and not (0 <= self.spo2_pct <= 100):
            raise ValidationError({"spo2_pct": "SpO2 percentage must be between 0 and 100."})
        if self.weight_kg is not None and self.weight_kg <= 0:
            raise ValidationError({"weight_kg": "Weight must be greater than zero."})
        if self.height_cm is not None and self.height_cm <= 0:
            raise ValidationError({"height_cm": "Height must be greater than zero."})

    def _detect_abnormal(self) -> bool:
        if self.temperature_c is not None and (
            Decimal(self.temperature_c) >= Decimal("38.0") or Decimal(self.temperature_c) < Decimal("35.0")
        ):
            return True
        if self.spo2_pct is not None and Decimal(self.spo2_pct) < Decimal("92"):
            return True
        if self.heart_rate_bpm is not None and (self.heart_rate_bpm > 100 or self.heart_rate_bpm < 50):
            return True
        if self.systolic_bp is not None and (self.systolic_bp >= 140 or self.systolic_bp < 90):
            return True
        if self.diastolic_bp is not None and (self.diastolic_bp >= 90 or self.diastolic_bp < 60):
            return True
        if self.respiratory_rate is not None and (self.respiratory_rate > 24 or self.respiratory_rate < 10):
            return True
        return False

    def save(self, *args, **kwargs):
        if not self.hospital_id and self.patient_id:
            self.hospital_id = self.patient.hospital_id
        if self.weight_kg is not None and self.height_cm is not None and self.height_cm > 0:
            height_m = Decimal(self.height_cm) / Decimal("100")
            self.bmi = (Decimal(self.weight_kg) / (height_m * height_m)).quantize(Decimal("0.01"))
        has_vital_measurement = any(
            val is not None
            for val in (
                self.temperature_c,
                self.heart_rate_bpm,
                self.systolic_bp,
                self.diastolic_bp,
                self.respiratory_rate,
                self.spo2_pct,
            )
        )
        if has_vital_measurement:
            self.is_abnormal = self._detect_abnormal()
        super().save(*args, **kwargs)


class Allergy(HospitalScopedModel):
    """Patient allergy and adverse reaction record."""

    class AllergyType(models.TextChoices):
        DRUG = "DRUG", "Drug / Medication"
        FOOD = "FOOD", "Food"
        ENVIRONMENTAL = "ENVIRONMENTAL", "Environmental"
        LATEX = "LATEX", "Latex"
        OTHER = "OTHER", "Other"

    class Severity(models.TextChoices):
        MILD = "MILD", "Mild"
        MODERATE = "MODERATE", "Moderate"
        SEVERE = "SEVERE", "Severe"
        LIFE_THREATENING = "LIFE_THREATENING", "Life Threatening"

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        INACTIVE = "INACTIVE", "Inactive"
        RESOLVED = "RESOLVED", "Resolved"

    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="allergies",
    )
    allergen = models.CharField(max_length=150, db_index=True)
    allergy_type = models.CharField(
        max_length=32,
        choices=AllergyType.choices,
        default=AllergyType.DRUG,
    )
    reaction = models.TextField(blank=True)
    severity = models.CharField(
        max_length=24,
        choices=Severity.choices,
        default=Severity.MODERATE,
        db_index=True,
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_allergies",
    )
    onset_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )

    class Meta:
        db_table = "medicore_allergies"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.patient.mrn} - {self.allergen} ({self.severity})"

    def save(self, *args, **kwargs):
        if not self.hospital_id and self.patient_id:
            self.hospital_id = self.patient.hospital_id
        super().save(*args, **kwargs)


class Diagnosis(HospitalScopedModel):
    """Clinical diagnosis coded with ICD-10 and clinical status."""

    class DiagnosisType(models.TextChoices):
        PRIMARY = "PRIMARY", "Primary"
        SECONDARY = "SECONDARY", "Secondary"
        DIFFERENTIAL = "DIFFERENTIAL", "Differential"
        RULE_OUT = "RULE_OUT", "Rule Out"

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        RESOLVED = "RESOLVED", "Resolved"
        CHRONIC = "CHRONIC", "Chronic"

    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="diagnoses",
    )
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="patient_diagnoses",
    )
    icd10_code = models.CharField(max_length=20, db_index=True, blank=True)
    description = models.CharField(max_length=255)
    diagnosis_type = models.CharField(
        max_length=24,
        choices=DiagnosisType.choices,
        default=DiagnosisType.PRIMARY,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )
    diagnosed_at = models.DateTimeField(default=timezone.now, db_index=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "medicore_diagnoses"
        ordering = ["-diagnosed_at", "-created_at"]

    def __str__(self) -> str:
        code = f"[{self.icd10_code}] " if self.icd10_code else ""
        return f"{self.patient.mrn} - {code}{self.description}"

    def save(self, *args, **kwargs):
        if not self.hospital_id and self.patient_id:
            self.hospital_id = self.patient.hospital_id
        super().save(*args, **kwargs)


class ClinicalNote(HospitalScopedModel):
    """Structured clinical note (SOAP, Progress, Consult, Procedure) with electronic signature."""

    class NoteType(models.TextChoices):
        SOAP = "SOAP", "SOAP Note"
        PROGRESS = "PROGRESS", "Progress Note"
        CONSULT = "CONSULT", "Consultation Note"
        PROCEDURE = "PROCEDURE", "Procedure Note"

    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.CASCADE,
        related_name="clinical_notes",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="authored_clinical_notes",
    )
    note_type = models.CharField(
        max_length=24,
        choices=NoteType.choices,
        default=NoteType.SOAP,
        db_index=True,
    )
    subjective = models.TextField(blank=True)
    objective = models.TextField(blank=True)
    assessment = models.TextField(blank=True)
    plan = models.TextField(blank=True)
    encounter_ref = models.CharField(max_length=80, blank=True, db_index=True)
    is_signed = models.BooleanField(default=False, db_index=True)
    signed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "medicore_clinical_notes"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.patient.mrn} - {self.note_type} ({'Signed' if self.is_signed else 'Draft'})"

    def save(self, *args, **kwargs):
        if not self.hospital_id and self.patient_id:
            self.hospital_id = self.patient.hospital_id
        super().save(*args, **kwargs)

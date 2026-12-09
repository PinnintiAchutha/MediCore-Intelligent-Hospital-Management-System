"""Models for Patient Demographics and Patient Documents."""
from __future__ import annotations

import uuid

from common.encryption import decrypt_value, encrypt_value, mask_sensitive
from common.models import HospitalScopedModel
from common.validators import validate_uploaded_file
from django.conf import settings
from django.db import models
from django.utils import timezone


class GenderChoices(models.TextChoices):
    MALE = "MALE", "Male"
    FEMALE = "FEMALE", "Female"
    OTHER = "OTHER", "Other"
    UNKNOWN = "UNKNOWN", "Unknown"


class BloodGroupChoices(models.TextChoices):
    A_POS = "A+", "A+"
    A_NEG = "A-", "A-"
    B_POS = "B+", "B+"
    B_NEG = "B-", "B-"
    AB_POS = "AB+", "AB+"
    AB_NEG = "AB-", "AB-"
    O_POS = "O+", "O+"
    O_NEG = "O-", "O-"
    UNKNOWN = "UNKNOWN", "Unknown"


class MaritalStatusChoices(models.TextChoices):
    SINGLE = "SINGLE", "Single"
    MARRIED = "MARRIED", "Married"
    DIVORCED = "DIVORCED", "Divorced"
    WIDOWED = "WIDOWED", "Widowed"
    OTHER = "OTHER", "Other"


class Patient(HospitalScopedModel):
    """Core patient demographic and portal identity record scoped to a hospital."""

    mrn = models.CharField(max_length=32, db_index=True, blank=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="patient_profile",
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(
        max_length=20,
        choices=GenderChoices.choices,
        default=GenderChoices.UNKNOWN,
    )
    blood_group = models.CharField(
        max_length=10,
        choices=BloodGroupChoices.choices,
        default=BloodGroupChoices.UNKNOWN,
        blank=True,
    )
    phone = models.CharField(max_length=32, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    emergency_contact_name = models.CharField(max_length=150, blank=True)
    emergency_contact_phone = models.CharField(max_length=32, blank=True)
    national_id_encrypted = models.TextField(blank=True)
    insurance_member_id = models.CharField(max_length=80, blank=True)
    marital_status = models.CharField(
        max_length=24,
        choices=MaritalStatusChoices.choices,
        blank=True,
    )
    occupation = models.CharField(max_length=120, blank=True)

    class Meta:
        db_table = "medicore_patients"
        unique_together = [("hospital", "mrn")]
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.mrn} - {self.full_name}"

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def age(self) -> int | None:
        if not self.date_of_birth:
            return None
        today = timezone.localdate()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )

    @property
    def masked_national_id(self) -> str:
        return mask_sensitive(self.national_id_encrypted)

    def set_national_id(self, raw_value: str | None) -> None:
        self.national_id_encrypted = encrypt_value(raw_value)

    def get_national_id(self) -> str:
        return decrypt_value(self.national_id_encrypted)

    def _generate_unique_mrn(self) -> str:
        while True:
            candidate = f"MRN-{uuid.uuid4().hex[:6].upper()}"
            qs = Patient.objects.filter(mrn=candidate)
            if self.hospital_id:
                qs = qs.filter(hospital_id=self.hospital_id)
            if not qs.exists():
                return candidate

    def save(self, *args, **kwargs):
        if not self.mrn:
            self.mrn = self._generate_unique_mrn()
        if self.national_id_encrypted and not self.national_id_encrypted.startswith("enc::"):
            self.national_id_encrypted = encrypt_value(self.national_id_encrypted)
        super().save(*args, **kwargs)


class PatientDocument(HospitalScopedModel):
    """Clinical or identity document attached to a patient record."""

    class DocumentType(models.TextChoices):
        LAB_REPORT = "LAB_REPORT", "Lab Report"
        PRESCRIPTION = "PRESCRIPTION", "Prescription"
        DISCHARGE_SUMMARY = "DISCHARGE_SUMMARY", "Discharge Summary"
        ID_PROOF = "ID_PROOF", "ID Proof"
        IMAGING = "IMAGING", "Imaging"
        OTHER = "OTHER", "Other"

    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name="documents",
    )
    document_type = models.CharField(
        max_length=32,
        choices=DocumentType.choices,
        default=DocumentType.OTHER,
        db_index=True,
    )
    title = models.CharField(max_length=200)
    file = models.FileField(
        upload_to="patient_documents/%Y/%m/",
        validators=[validate_uploaded_file],
    )
    ocr_extracted_text = models.TextField(blank=True)
    ai_classified_category = models.CharField(max_length=64, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_patient_documents",
    )

    class Meta:
        db_table = "medicore_patient_documents"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.patient.mrn} - {self.title} ({self.document_type})"

    def save(self, *args, **kwargs):
        if not self.hospital_id and self.patient_id:
            self.hospital_id = self.patient.hospital_id
        super().save(*args, **kwargs)

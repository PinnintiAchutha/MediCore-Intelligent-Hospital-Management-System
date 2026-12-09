"""Models for Insurance Providers, Policies, and Claims."""
from __future__ import annotations

import uuid
from decimal import Decimal

from common.models import HospitalScopedModel
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def _generate_claim_number() -> str:
    stamp = timezone.now().strftime("%Y%m%d")
    return f"CLM-{stamp}-{uuid.uuid4().hex[:6].upper()}"


class InsuranceProvider(HospitalScopedModel):
    """Payer organization offering medical insurance plans."""

    PAYER_TYPES = [
        ("PRIVATE", "Private Insurer"),
        ("GOVERNMENT", "Government Scheme"),
        ("CORPORATE", "Corporate TPA / Employer"),
    ]

    code = models.CharField(max_length=32, db_index=True)
    name = models.CharField(max_length=200)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=32, blank=True)
    payer_type = models.CharField(max_length=24, choices=PAYER_TYPES, default="PRIVATE")
    claim_portal_url = models.URLField(blank=True)

    class Meta:
        db_table = "medicore_insurance_providers"
        unique_together = [("hospital", "code")]
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class InsurancePolicy(HospitalScopedModel):
    """Patient insurance policy linked to an insurance provider."""

    STATUS_CHOICES = [
        ("ACTIVE", "Active"),
        ("EXPIRED", "Expired"),
        ("SUSPENDED", "Suspended"),
    ]

    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.PROTECT,
        related_name="insurance_policies",
    )
    provider = models.ForeignKey(
        InsuranceProvider,
        on_delete=models.PROTECT,
        related_name="policies",
    )
    policy_number = models.CharField(max_length=80, db_index=True)
    group_number = models.CharField(max_length=80, blank=True)
    coverage_limit = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    deductible = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    valid_from = models.DateField()
    valid_to = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="ACTIVE", db_index=True)

    class Meta:
        db_table = "medicore_insurance_policies"
        unique_together = [("hospital", "provider", "policy_number")]
        ordering = ["-valid_to"]

    def __str__(self) -> str:
        return f"{self.policy_number} ({self.provider.name})"

    def clean(self) -> None:
        if self.valid_to and self.valid_from and self.valid_to < self.valid_from:
            raise ValidationError("Policy valid_to date must be on or after valid_from.")
        if self.coverage_limit < 0 or self.deductible < 0:
            raise ValidationError("Coverage limit and deductible cannot be negative.")


class InsuranceClaim(HospitalScopedModel):
    """Claim submitted against an insurance policy for a patient invoice."""

    STATUS_CHOICES = [
        ("DRAFT", "Draft"),
        ("SUBMITTED", "Submitted"),
        ("UNDER_REVIEW", "Under Review"),
        ("APPROVED", "Approved"),
        ("PARTIALLY_APPROVED", "Partially Approved"),
        ("DENIED", "Denied"),
        ("SETTLED", "Settled"),
    ]

    claim_number = models.CharField(max_length=40, unique=True, db_index=True, blank=True)
    policy = models.ForeignKey(
        InsurancePolicy,
        on_delete=models.PROTECT,
        related_name="claims",
    )
    invoice = models.ForeignKey(
        "billing.Invoice",
        on_delete=models.PROTECT,
        related_name="insurance_claims",
    )
    claimed_amount = models.DecimalField(max_digits=12, decimal_places=2)
    approved_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="DRAFT", db_index=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    adjudicated_at = models.DateTimeField(null=True, blank=True)
    denial_reason = models.TextField(blank=True)

    class Meta:
        db_table = "medicore_insurance_claims"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.claim_number} ({self.status})"

    @property
    def patient(self):
        return self.policy.patient

    def clean(self) -> None:
        if self.claimed_amount <= 0:
            raise ValidationError("Claimed amount must be greater than zero.")
        if self.approved_amount < 0:
            raise ValidationError("Approved amount cannot be negative.")

    def save(self, *args, **kwargs):
        if self.hospital_id is None and self.invoice_id:
            self.hospital_id = self.invoice.hospital_id
        if not self.claim_number:
            candidate = _generate_claim_number()
            while InsuranceClaim.objects.filter(claim_number=candidate).exists():
                candidate = _generate_claim_number()
            self.claim_number = candidate
        super().save(*args, **kwargs)

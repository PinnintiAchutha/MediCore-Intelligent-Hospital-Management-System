"""Serializers for Insurance Providers, Policies, and Claims."""
from __future__ import annotations

from decimal import Decimal

from rest_framework import serializers

from apps.insurance.models import InsuranceClaim, InsurancePolicy, InsuranceProvider


class InsuranceProviderSerializer(serializers.ModelSerializer):
    class Meta:
        model = InsuranceProvider
        fields = [
            "id",
            "hospital",
            "code",
            "name",
            "contact_email",
            "contact_phone",
            "payer_type",
            "claim_portal_url",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]


class InsurancePolicySerializer(serializers.ModelSerializer):
    provider_name = serializers.CharField(source="provider.name", read_only=True)
    patient_display = serializers.SerializerMethodField()

    class Meta:
        model = InsurancePolicy
        fields = [
            "id",
            "hospital",
            "patient",
            "patient_display",
            "provider",
            "provider_name",
            "policy_number",
            "group_number",
            "coverage_limit",
            "deductible",
            "valid_from",
            "valid_to",
            "status",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]

    def get_patient_display(self, obj: InsurancePolicy) -> str:
        return str(obj.patient) if obj.patient_id else ""

    def validate(self, attrs):
        valid_from = attrs.get("valid_from", getattr(self.instance, "valid_from", None))
        valid_to = attrs.get("valid_to", getattr(self.instance, "valid_to", None))
        if valid_from and valid_to and valid_to < valid_from:
            raise serializers.ValidationError({"valid_to": "Policy end date must be on or after start date."})
        return attrs


class InsuranceClaimSerializer(serializers.ModelSerializer):
    policy_number = serializers.CharField(source="policy.policy_number", read_only=True)
    provider_name = serializers.CharField(source="policy.provider.name", read_only=True)
    invoice_number = serializers.CharField(source="invoice.invoice_number", read_only=True)

    class Meta:
        model = InsuranceClaim
        fields = [
            "id",
            "hospital",
            "claim_number",
            "policy",
            "policy_number",
            "provider_name",
            "invoice",
            "invoice_number",
            "claimed_amount",
            "approved_amount",
            "status",
            "submitted_at",
            "adjudicated_at",
            "denial_reason",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "claim_number",
            "submitted_at",
            "adjudicated_at",
            "created_at",
            "updated_at",
        ]

    def validate_claimed_amount(self, value: Decimal) -> Decimal:
        if value <= 0:
            raise serializers.ValidationError("Claimed amount must be greater than zero.")
        return value

    def validate(self, attrs):
        policy = attrs.get("policy", getattr(self.instance, "policy", None))
        invoice = attrs.get("invoice", getattr(self.instance, "invoice", None))
        if policy and invoice and policy.patient_id != invoice.patient_id:
            raise serializers.ValidationError("Insurance policy patient must match invoice patient.")
        return attrs


class ClaimAdjudicationInputSerializer(serializers.Serializer):
    ADJUDICATION_DECISIONS = [
        ("UNDER_REVIEW", "Under Review"),
        ("APPROVED", "Approved"),
        ("PARTIALLY_APPROVED", "Partially Approved"),
        ("DENIED", "Denied"),
        ("SETTLED", "Settled"),
    ]

    decision = serializers.ChoiceField(choices=ADJUDICATION_DECISIONS)
    approved_amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        allow_null=True,
    )
    denial_reason = serializers.CharField(required=False, allow_blank=True, default="")

"""ViewSets for Insurance Providers, Policies, and Claims."""
from __future__ import annotations

from decimal import Decimal

from common.exceptions import BusinessRuleViolation
from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import CLINICAL_ROLES, FINANCE_ROLES, ROLE_PATIENT
from django.db import transaction
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.insurance.models import InsuranceClaim, InsurancePolicy, InsuranceProvider
from apps.insurance.serializers import (
    ClaimAdjudicationInputSerializer,
    InsuranceClaimSerializer,
    InsurancePolicySerializer,
    InsuranceProviderSerializer,
)


class InsuranceProviderViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD for insurance providers and payers."""

    queryset = InsuranceProvider.objects.select_related("hospital").all()
    serializer_class = InsuranceProviderSerializer
    allowed_roles = FINANCE_ROLES
    read_roles = FINANCE_ROLES | CLINICAL_ROLES | {ROLE_PATIENT}
    search_fields = ["code", "name", "contact_email"]
    filterset_fields = ["payer_type", "hospital"]
    ordering_fields = ["name", "code", "created_at"]


class InsurancePolicyViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD for patient insurance policies."""

    queryset = InsurancePolicy.objects.select_related("hospital", "patient", "provider").all()
    serializer_class = InsurancePolicySerializer
    allowed_roles = FINANCE_ROLES
    read_roles = FINANCE_ROLES | CLINICAL_ROLES | {ROLE_PATIENT}
    search_fields = ["policy_number", "group_number", "provider__name"]
    filterset_fields = ["status", "provider", "patient", "hospital"]
    ordering_fields = ["valid_to", "valid_from", "coverage_limit", "created_at"]


class InsuranceClaimViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD and claim submission/adjudication workflow for insurance claims."""

    queryset = InsuranceClaim.objects.select_related(
        "hospital",
        "policy",
        "policy__provider",
        "policy__patient",
        "invoice",
    ).all()
    serializer_class = InsuranceClaimSerializer
    allowed_roles = FINANCE_ROLES
    read_roles = FINANCE_ROLES | {ROLE_PATIENT}
    search_fields = ["claim_number", "policy__policy_number", "invoice__invoice_number"]
    filterset_fields = ["status", "policy", "invoice", "hospital"]
    ordering_fields = ["created_at", "submitted_at", "adjudicated_at", "claimed_amount"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if getattr(user, "role", None) == ROLE_PATIENT:
            return qs.filter(policy__patient__user=user)
        return qs

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        claim = self.get_object()
        if claim.status != "DRAFT":
            raise BusinessRuleViolation(f"Only DRAFT claims can be submitted (current status: {claim.status}).")
        if claim.policy.status != "ACTIVE":
            raise BusinessRuleViolation(f"Cannot submit claim against a {claim.policy.status} policy.")
        if claim.claimed_amount <= Decimal("0.00"):
            raise BusinessRuleViolation("Claimed amount must be greater than zero.")

        claim.status = "SUBMITTED"
        claim.submitted_at = timezone.now()
        claim.save(update_fields=["status", "submitted_at", "updated_at"])
        return Response(InsuranceClaimSerializer(claim).data)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def adjudicate(self, request, pk=None):
        serializer = ClaimAdjudicationInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        claim = InsuranceClaim.objects.select_for_update().get(pk=self.get_object().pk)
        decision = serializer.validated_data["decision"]
        approved_amount = serializer.validated_data.get("approved_amount")
        denial_reason = serializer.validated_data.get("denial_reason", "").strip()

        if claim.status == "DRAFT":
            raise BusinessRuleViolation("Draft claims must be submitted before adjudication.")
        if claim.status in {"DENIED", "SETTLED"}:
            raise BusinessRuleViolation(f"Claim is already finalized with status {claim.status}.")
        if decision == "SETTLED" and claim.status not in {"SUBMITTED", "UNDER_REVIEW", "APPROVED", "PARTIALLY_APPROVED"}:
            raise BusinessRuleViolation(f"Cannot settle claim from status {claim.status}.")

        if decision == "DENIED":
            if not denial_reason:
                raise BusinessRuleViolation("denial_reason is required when denying a claim.")
            claim.approved_amount = Decimal("0.00")
            claim.denial_reason = denial_reason
        elif decision == "APPROVED":
            final_approved = claim.claimed_amount if approved_amount is None else approved_amount
            if final_approved <= Decimal("0.00") or final_approved > claim.claimed_amount:
                raise BusinessRuleViolation("approved_amount must be > 0 and <= claimed_amount.")
            claim.approved_amount = Decimal(final_approved).quantize(Decimal("0.01"))
            claim.denial_reason = denial_reason
        elif decision == "PARTIALLY_APPROVED":
            if approved_amount is None or approved_amount <= Decimal("0.00") or approved_amount >= claim.claimed_amount:
                raise BusinessRuleViolation(
                    "PARTIALLY_APPROVED requires approved_amount > 0 and < claimed_amount."
                )
            claim.approved_amount = Decimal(approved_amount).quantize(Decimal("0.01"))
            claim.denial_reason = denial_reason
        elif decision == "SETTLED":
            if approved_amount is not None:
                if approved_amount <= Decimal("0.00") or approved_amount > claim.claimed_amount:
                    raise BusinessRuleViolation("approved_amount must be > 0 and <= claimed_amount.")
                claim.approved_amount = Decimal(approved_amount).quantize(Decimal("0.01"))
            elif claim.approved_amount <= Decimal("0.00"):
                claim.approved_amount = claim.claimed_amount
            claim.denial_reason = denial_reason
        elif decision == "UNDER_REVIEW":
            if denial_reason:
                claim.denial_reason = denial_reason

        claim.status = decision
        if decision in {"APPROVED", "PARTIALLY_APPROVED", "DENIED", "SETTLED"}:
            claim.adjudicated_at = timezone.now()
        claim.save(
            update_fields=[
                "status",
                "approved_amount",
                "denial_reason",
                "adjudicated_at",
                "updated_at",
            ]
        )
        return Response(InsuranceClaimSerializer(claim).data)

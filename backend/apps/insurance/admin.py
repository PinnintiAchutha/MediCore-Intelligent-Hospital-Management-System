"""Django Admin configuration for insurance models."""
from __future__ import annotations

from django.contrib import admin

from apps.insurance.models import InsuranceClaim, InsurancePolicy, InsuranceProvider


@admin.register(InsuranceProvider)
class InsuranceProviderAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "payer_type", "contact_email", "contact_phone", "hospital", "is_active")
    list_filter = ("payer_type", "hospital", "is_active")
    search_fields = ("code", "name", "contact_email")
    ordering = ("name",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(InsurancePolicy)
class InsurancePolicyAdmin(admin.ModelAdmin):
    list_display = (
        "policy_number",
        "patient",
        "provider",
        "coverage_limit",
        "deductible",
        "valid_from",
        "valid_to",
        "status",
        "hospital",
    )
    list_filter = ("status", "provider", "hospital", "is_active")
    search_fields = ("policy_number", "group_number", "patient__mrn", "provider__name")
    ordering = ("-valid_to",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(InsuranceClaim)
class InsuranceClaimAdmin(admin.ModelAdmin):
    list_display = (
        "claim_number",
        "policy",
        "invoice",
        "claimed_amount",
        "approved_amount",
        "status",
        "submitted_at",
        "adjudicated_at",
        "hospital",
    )
    list_filter = ("status", "hospital", "is_active")
    search_fields = ("claim_number", "policy__policy_number", "invoice__invoice_number")
    ordering = ("-created_at",)
    readonly_fields = ("id", "claim_number", "created_at", "updated_at")

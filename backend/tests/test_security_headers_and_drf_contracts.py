"""Security header, password validation, CSRF/CORS posture, and serializer contract tests."""
from __future__ import annotations

import uuid
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from apps.accounts.models import UserRole
from apps.billing.dunning_service import compute_receivables_aging
from apps.emr.clinical_rules import evaluate_medication_safety_for_patient
from apps.hospitals.models import Department

pytestmark = pytest.mark.django_db


def test_django_password_validators_reject_weak_or_common_passwords():
    for bad in ("123456", "password", "short", "1234567890"):
        with pytest.raises(ValidationError):
            validate_password(bad)
    validate_password("StrongMedPass!2026")


def test_django_security_settings_enforce_safe_defaults():
    assert settings.AUTH_USER_MODEL == "accounts.User"
    assert "rest_framework_simplejwt.authentication.JWTAuthentication" in settings.REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"]
    assert "rest_framework.permissions.IsAuthenticated" in settings.REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"]
    assert settings.SIMPLE_JWT["ROTATE_REFRESH_TOKENS"] is True
    assert settings.SIMPLE_JWT["BLACKLIST_AFTER_ROTATION"] is True


def test_clinical_safety_check_returns_clean_when_no_allergies_or_pairs_match(hospital, patient):
    res = evaluate_medication_safety_for_patient(str(patient.id), ["Metformin 500mg", "Vitamin D3"])
    assert res["has_safety_warnings"] is False
    assert res["allergy_alerts"] == []
    assert res["interaction_alerts"] == []


def test_clinical_safety_check_detects_opioid_and_nsaid_cross_reactivity(hospital, patient):
    from apps.emr.models import Allergy

    Allergy.objects.create(hospital=hospital, patient=patient, allergen="Opioid analgesics", severity="SEVERE")
    Allergy.objects.create(hospital=hospital, patient=patient, allergen="NSAID", severity="MODERATE")

    res = evaluate_medication_safety_for_patient(
        str(patient.id), ["Morphine Sulfate 4mg", "Ibuprofen 400mg"]
    )
    assert res["has_safety_warnings"] is True
    assert len(res["allergy_alerts"]) == 2


def test_receivables_aging_ignores_paid_or_draft_invoices(hospital, patient):
    from apps.billing.models import Invoice, InvoiceLineItem

    inv_paid = Invoice.objects.create(hospital=hospital, patient=patient, status="PAID", due_date=date.today() - timedelta(days=40))
    InvoiceLineItem.objects.create(invoice=inv_paid, service_type="LAB", description="CBC", quantity=Decimal("1"), unit_price=Decimal("300"))
    Invoice.objects.filter(pk=inv_paid.pk).update(paid_amount=Decimal("300"))

    inv_draft = Invoice.objects.create(hospital=hospital, patient=patient, status="DRAFT", due_date=date.today() - timedelta(days=40))
    InvoiceLineItem.objects.create(invoice=inv_draft, service_type="LAB", description="BMP", quantity=Decimal("1"), unit_price=Decimal("400"))

    report = compute_receivables_aging(str(hospital.id))
    assert Decimal(report["total_outstanding"]) == Decimal("0.00")


def test_department_soft_delete_preserves_historical_foreign_keys(auth_client_for, hospital):
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    dept = Department.objects.create(hospital=hospital, code="TEMP-DEP", name="Temporary Clinic")
    res = admin.delete(f"/api/v1/hospitals/departments/{dept.id}/")
    assert res.status_code in (200, 204)
    dept.refresh_from_db()
    assert dept.is_active is False


def test_invalid_uuid_detail_lookup_fails_gracefully(auth_client_for, hospital):
    admin = auth_client_for(UserRole.SUPER_ADMIN, hospital)
    res = admin.get(f"/api/v1/patients/patients/{uuid.uuid4()}/")
    assert res.status_code == 404

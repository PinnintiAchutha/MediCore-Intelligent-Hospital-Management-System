"""Tests for executive operational telemetry, integrity check endpoint, and clinical safety rules."""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.billing.models import Invoice, InvoiceLineItem, Payment
from apps.emr.models import Allergy, VitalSign
from apps.ipd.models import IPDAdmission
from apps.laboratory.models import LabOrder, LabTestCatalog
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_executive_telemetry_endpoint_computes_real_hospital_metrics(
    auth_client_for, hospital, department, doctor, doctor_user, patient
):
    now = timezone.now()
    IPDAdmission.objects.create(
        hospital=hospital,
        patient=patient,
        attending_doctor=doctor,
        department=department,
        admission_type="ELECTIVE",
        admission_reason="Cardiac monitoring",
        admitted_at=now - timedelta(days=4),
        actual_discharge_at=now,
        status="DISCHARGED",
    )
    inv = Invoice.objects.create(
        hospital=hospital,
        patient=patient,
        status="PARTIALLY_PAID",
        paid_amount=Decimal("1500.00"),
    )
    InvoiceLineItem.objects.create(
        invoice=inv,
        service_type="WARD",
        description="Cardiac Monitoring",
        quantity=Decimal("1.00"),
        unit_price=Decimal("2000.00"),
    )
    Payment.objects.create(
        hospital=hospital,
        invoice=inv,
        amount=Decimal("1500.00"),
        payment_method="CARD",
        paid_at=now,
    )
    cat = LabTestCatalog.objects.create(hospital=hospital, code="EXEC-TROP", name="Troponin-I", price=Decimal("700"))
    LabOrder.objects.create(hospital=hospital, patient=patient, ordered_by=doctor_user, test=cat, priority="STAT", status="VERIFIED")

    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    res = admin.get("/api/v1/analytics/executive-summary/?days=30")
    assert res.status_code == 200
    assert res.data["bed_metrics"]["discharged_count"] == 1
    assert res.data["bed_metrics"]["avg_length_of_stay_days"] >= 3.5
    assert res.data["diagnostics_metrics"]["verified_lab_orders"] == 1
    assert res.data["diagnostics_metrics"]["lab_completion_pct"] == 100.0
    assert res.data["revenue_cycle_metrics"]["collection_efficiency_pct"] == 75.0
    assert isinstance(res.data["department_utilization"], list)


def test_executive_telemetry_and_integrity_endpoints_enforce_rbac(auth_client_for, hospital):
    patient_client = auth_client_for(UserRole.PATIENT, hospital)
    assert patient_client.get("/api/v1/analytics/executive-summary/").status_code == 403
    assert patient_client.get("/api/v1/analytics/integrity-check/").status_code == 403

    doctor_client = auth_client_for(UserRole.DOCTOR, hospital)
    assert doctor_client.get("/api/v1/analytics/integrity-check/").status_code == 403

    admin_client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    chk = admin_client.get("/api/v1/analytics/integrity-check/")
    assert chk.status_code == 200
    assert chk.data["status"] == "HEALTHY"


def test_clinical_safety_check_detects_allergy_cross_reactivity_interactions_and_vitals(
    auth_client_for, hospital, doctor_user, patient
):
    Allergy.objects.create(
        hospital=hospital,
        patient=patient,
        allergen="Penicillin",
        severity="SEVERE",
        reaction="Anaphylaxis",
    )
    VitalSign.objects.create(
        hospital=hospital,
        patient=patient,
        recorded_by=doctor_user,
        systolic_bp=84,
        diastolic_bp=52,
        heart_rate_bpm=134,
        spo2_pct=89,
    )

    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    res = doc.post(
        "/api/v1/emr/clinical-safety-check/",
        {
            "patient": str(patient.id),
            "medications": ["Amoxicillin 500mg", "Warfarin 5mg", "Aspirin 75mg"],
        },
        format="json",
    )
    assert res.status_code == 200
    assert res.data["has_safety_warnings"] is True
    assert any(a["match_type"] == "CLASS_CROSS_REACTIVITY" for a in res.data["allergy_alerts"])
    assert any("warfarin + aspirin" in i["pair"] for i in res.data["interaction_alerts"])
    assert len(res.data["latest_vital_flags"]) == 3


def test_clinical_safety_check_requires_clinical_or_pharmacy_role(auth_client_for, hospital, patient):
    acc = auth_client_for(UserRole.ACCOUNTANT, hospital)
    res = acc.post(
        "/api/v1/emr/clinical-safety-check/",
        {"patient": str(patient.id), "medications": ["Paracetamol"]},
        format="json",
    )
    assert res.status_code == 403

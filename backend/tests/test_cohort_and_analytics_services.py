"""Tests for Clinical Cohort LOS analytics and Pharmacy ABC/VED classification endpoints."""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.ipd.models import IPDAdmission
from apps.laboratory.models import LabOrder, LabTestCatalog
from apps.pharmacy.models import Medicine
from apps.radiology.models import RadiologyOrder
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_clinical_cohorts_endpoint_computes_los_and_turnaround(
    auth_client_for, hospital, department, doctor, doctor_user, patient
):
    now = timezone.now()
    IPDAdmission.objects.create(
        hospital=hospital,
        patient=patient,
        attending_doctor=doctor,
        department=department,
        admission_type="EMERGENCY",
        admission_reason="Observation",
        admitted_at=now - timedelta(days=3),
        actual_discharge_at=now,
        status="DISCHARGED",
    )
    cat = LabTestCatalog.objects.create(hospital=hospital, code="COH-1", name="Electrolytes", price=Decimal("250"))
    LabOrder.objects.create(hospital=hospital, patient=patient, ordered_by=doctor_user, test=cat, status="VERIFIED", priority="STAT")
    RadiologyOrder.objects.create(hospital=hospital, patient=patient, ordered_by=doctor_user, modality="XRAY", body_part="Chest", status="REPORTED")

    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    res = admin.get("/api/v1/analytics/clinical-cohorts/")
    assert res.status_code == 200
    assert res.data["ipd_cohorts"]["discharged_count"] == 1
    assert res.data["ipd_cohorts"]["avg_length_of_stay_days"] >= 2.5
    assert res.data["diagnostics_turnaround"]["lab_completion_rate_pct"] == 100.0
    assert res.data["diagnostics_turnaround"]["radiology_completion_rate_pct"] == 100.0


def test_pharmacy_abc_ved_classification_endpoint(auth_client_for, hospital):
    Medicine.objects.create(
        hospital=hospital, sku="ABC-1", name="Meropenem", generic_name="Meropenem", category="ANTIBIOTIC", unit_price=Decimal("800"), current_stock=50, reorder_level=10
    )
    Medicine.objects.create(
        hospital=hospital, sku="ABC-2", name="Paracetamol", generic_name="Acetaminophen", category="ANALGESIC", unit_price=Decimal("2"), current_stock=100, reorder_level=200
    )
    admin = auth_client_for(UserRole.PHARMACIST, hospital)
    res = admin.get("/api/v1/analytics/pharmacy-abc-ved/")
    assert res.status_code == 200
    assert res.data["total_skus"] == 2
    assert res.data["low_stock_skus"] == 1
    by_sku = {item["sku"]: item for item in res.data["items"]}
    assert by_sku["ABC-1"]["abc_class"] == "A"
    assert by_sku["ABC-1"]["ved_class"] == "V"
    assert by_sku["ABC-2"]["ved_class"] == "E"


def test_patient_cannot_access_clinical_cohorts_or_abc_ved(auth_client_for, hospital):
    pt = auth_client_for(UserRole.PATIENT, hospital)
    assert pt.get("/api/v1/analytics/clinical-cohorts/").status_code == 403
    assert pt.get("/api/v1/analytics/pharmacy-abc-ved/").status_code == 403

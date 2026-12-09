"""Tests for hospital patient flow funnel and pharmacy formulary audit services & endpoints."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.appointments.models import Appointment
from apps.emergency.models import EmergencyVisit
from apps.ipd.models import DischargeSummary, IPDAdmission
from apps.opd.models import OPDVisit
from apps.pharmacy.drug_formulary_service import build_formulary_audit_report
from apps.pharmacy.models import Medicine, MedicineBatch
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_patient_flow_funnel_tracks_cross_department_stages(
    auth_client_for, hospital, department, doctor, doctor_user, patient
):
    Appointment.objects.create(
        hospital=hospital,
        patient=patient,
        doctor=doctor,
        department=department,
        scheduled_date=date.today(),
        scheduled_time="10:00:00",
        status="COMPLETED",
    )
    OPDVisit.objects.create(hospital=hospital, patient=patient, doctor=doctor, department=department, chief_complaint="Checkup", status="COMPLETED")
    EmergencyVisit.objects.create(hospital=hospital, patient=patient, arrival_mode="AMBULANCE", chief_complaint="Dyspnea")
    adm = IPDAdmission.objects.create(
        hospital=hospital,
        patient=patient,
        attending_doctor=doctor,
        department=department,
        admission_type="EMERGENCY",
        admission_reason="Observation",
        status="DISCHARGED",
        actual_discharge_at=timezone.now(),
    )
    DischargeSummary.objects.create(
        hospital=hospital,
        admission=adm,
        patient=patient,
        prepared_by=doctor_user,
        discharge_disposition="HOME",
        final_diagnosis="Resolved dyspnea",
        hospital_course="Responded to nebulizers",
        is_finalized=True,
    )

    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    res = admin.get("/api/v1/analytics/patient-flow/?days=30")
    assert res.status_code == 200
    by_stage = {s["stage"]: s["count"] for s in res.data["stages"]}
    assert by_stage["Appointments Scheduled"] >= 1
    assert by_stage["Emergency Intakes"] >= 1
    assert by_stage["Finalized Discharges"] >= 1
    assert res.data["conversion_rates"]["er_to_ipd_conversion_pct"] == 100.0
    assert len(res.data["er_intake_by_time_block"]) == 6


def test_formulary_audit_endpoint_classifies_zero_stock_and_expiry_horizons(auth_client_for, hospital):
    m_zero = Medicine.objects.create(
        hospital=hospital, sku="FORM-ZERO", name="Epinephrine 1mg", category="CARDIAC", unit_price=Decimal("45.00"), current_stock=0, reorder_level=10
    )
    m_exp = Medicine.objects.create(
        hospital=hospital, sku="FORM-EXP", name="Ceftriaxone 1g", category="ANTIBIOTIC", unit_price=Decimal("100.00"), current_stock=20, reorder_level=5
    )
    today = date.today()
    MedicineBatch.objects.create(
        hospital=hospital, medicine=m_exp, batch_number="B-EXP", quantity_received=5, quantity_remaining=5, expiry_date=today - timedelta(days=1), cost_price=Decimal("50")
    )
    MedicineBatch.objects.create(
        hospital=hospital, medicine=m_exp, batch_number="B-20D", quantity_received=15, quantity_remaining=15, expiry_date=today + timedelta(days=20), cost_price=Decimal("50")
    )

    report = build_formulary_audit_report(str(hospital.id))
    assert report["zero_stock_count"] == 1
    assert report["expiry_risk_bands"]["already_expired"]["batches"] == 1
    assert report["expiry_risk_bands"]["days_0_30"]["units"] == 15

    pharm = auth_client_for(UserRole.PHARMACIST, hospital)
    res = pharm.get("/api/v1/pharmacy/medicines/formulary-audit/")
    assert res.status_code == 200
    assert Decimal(res.data["total_retail_valuation"]) > Decimal("0.00")

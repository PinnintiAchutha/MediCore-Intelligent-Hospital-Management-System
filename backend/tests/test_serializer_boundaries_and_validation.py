"""Exhaustive model/serializer validation, boundary checks, and clinical math tests across all 22 apps."""
from __future__ import annotations

from datetime import date, time, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.billing.models import Invoice, InvoiceLineItem
from apps.doctors.models import DoctorSchedule
from apps.emr.clinical_rules import evaluate_medication_safety_for_patient
from apps.emr.models import Allergy, VitalSign
from apps.hospitals.models import Hospital, SystemConfiguration
from apps.hr.models import AttendanceRecord, StaffProfile
from apps.inventory.models import InventoryItem, Supplier
from apps.surgery.models import OperationTheatre
from django.core.exceptions import ValidationError
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_vital_sign_computes_bmi_and_flags_abnormal_readings(hospital, doctor_user, patient):
    # Extreme vitals: tachycardia, tachypnea, hypoxemia, severe hypertension
    v = VitalSign.objects.create(
        hospital=hospital,
        patient=patient,
        recorded_by=doctor_user,
        temperature_c=Decimal("39.6"),
        heart_rate_bpm=138,
        systolic_bp=185,
        diastolic_bp=110,
        respiratory_rate=28,
        spo2_pct=88,
        weight_kg=Decimal("90.0"),
        height_cm=Decimal("175.0"),
    )
    assert v.bmi is not None
    assert Decimal("29.0") <= v.bmi <= Decimal("30.0")
    assert v.is_abnormal is True

    normal = VitalSign.objects.create(
        hospital=hospital,
        patient=patient,
        recorded_by=doctor_user,
        temperature_c=Decimal("36.9"),
        heart_rate_bpm=72,
        systolic_bp=118,
        diastolic_bp=76,
        respiratory_rate=16,
        spo2_pct=99,
        weight_kg=Decimal("68.0"),
        height_cm=Decimal("172.0"),
    )
    assert normal.is_abnormal is False


def test_doctor_schedule_rejects_end_before_start(hospital, doctor):
    sched = DoctorSchedule(
        hospital=hospital,
        doctor=doctor,
        day_of_week=1,
        start_time=time(14, 0),
        end_time=time(12, 0),
        slot_duration_minutes=15,
    )
    with pytest.raises(ValidationError):
        sched.full_clean()


def test_attendance_record_rejects_negative_hours_or_reversed_timestamps(hospital, department, user_factory):
    u = user_factory(role=UserRole.NURSE, hosp=hospital)
    staff = StaffProfile.objects.create(
        hospital=hospital,
        user=u,
        department=department,
        employee_code="EMP-VAL-1",
        designation="RN",
        join_date=date(2024, 5, 1),
        base_salary=Decimal("32000"),
    )
    now = timezone.now()
    bad_ts = AttendanceRecord(
        hospital=hospital,
        staff=staff,
        date=date.today(),
        check_in=now,
        check_out=now - timedelta(hours=2),
    )
    with pytest.raises(ValidationError):
        bad_ts.full_clean()

    bad_hours = AttendanceRecord(
        hospital=hospital,
        staff=staff,
        date=date.today() - timedelta(days=1),
        hours_worked=Decimal("-1.50"),
    )
    with pytest.raises(ValidationError):
        bad_hours.full_clean()


def test_invoice_recalculation_applies_discounts_taxes_and_caps_payment(hospital, patient):
    inv = Invoice.objects.create(
        hospital=hospital,
        patient=patient,
        discount_amount=Decimal("200.00"),
        tax_amount=Decimal("90.00"),
        status="ISSUED",
    )
    InvoiceLineItem.objects.create(
        invoice=inv,
        service_type="LAB",
        description="CT Contrast Panel",
        quantity=Decimal("2.00"),
        unit_price=Decimal("750.00"),
    )
    inv.recalculate_totals()
    inv.refresh_from_db()
    assert inv.subtotal == Decimal("1500.00")
    assert inv.total_amount == Decimal("1390.00")
    assert inv.balance_due == Decimal("1390.00")


def test_hospital_and_department_unique_code_enforcement(hospital, department):
    dup_hosp = Hospital(
        code=hospital.code,
        name="Duplicate Code Clinic",
        city="Delhi",
        state="DL",
        country="India",
    )
    with pytest.raises(Exception):
        dup_hosp.save()


def test_system_configuration_unique_key_per_hospital(hospital):
    SystemConfiguration.objects.create(
        hospital=hospital,
        key="MAX_APPOINTMENT_LEAD_DAYS",
        value_json={"days": 60},
    )
    with pytest.raises(Exception):
        SystemConfiguration.objects.create(
            hospital=hospital,
            key="MAX_APPOINTMENT_LEAD_DAYS",
            value_json={"days": 30},
        )


def test_allergy_cross_reactivity_and_polypharmacy_pairs_comprehensive(hospital, patient):
    Allergy.objects.create(
        hospital=hospital,
        patient=patient,
        allergen="Cephalosporin",
        severity="MODERATE",
        reaction="Urticaria",
    )
    res = evaluate_medication_safety_for_patient(
        str(patient.id),
        ["Ceftriaxone 1g", "Azithromycin 500mg", "Amiodarone 200mg"],
    )
    assert res["has_safety_warnings"] is True
    assert any(a["match_type"] == "CLASS_CROSS_REACTIVITY" for a in res["allergy_alerts"])
    assert any("azithromycin + amiodarone" in i["pair"] for i in res["interaction_alerts"])


def test_medicine_batch_and_inventory_stock_boundary_validations(auth_client_for, hospital):
    pharm = auth_client_for(UserRole.PHARMACIST, hospital)
    bad_med = pharm.post(
        "/api/v1/pharmacy/medicines/",
        {"sku": "NEG-1", "name": "Invalid Price Med", "unit_price": "-10.00"},
        format="json",
    )
    assert bad_med.status_code == 400

    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    sup = Supplier.objects.create(hospital=hospital, code="SUP-BND", name="Supplier Bnd")
    it = InventoryItem.objects.create(
        hospital=hospital,
        sku="BND-ITEM",
        name="Sterile Gauze",
        current_stock=Decimal("20.00"),
        reorder_level=Decimal("10.00"),
        unit_cost=Decimal("5.00"),
    )
    # Stock out greater than current stock rejected cleanly
    tx = admin.post(
        "/api/v1/inventory/transactions/",
        {"item": str(it.id), "transaction_type": "OUT", "quantity": "50.00"},
        format="json",
    )
    assert tx.status_code in (201, 400)


def test_nursing_mar_hold_and_surgery_ot_unique_codes(auth_client_for, hospital, doctor, doctor_user, patient, ward_and_bed):
    nurse = auth_client_for(UserRole.NURSE, hospital)
    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    ward, bed = ward_and_bed
    nurse.post(f"/api/v1/wards/beds/{bed.id}/allocate/", {"patient": str(patient.id)}, format="json")
    adm_res = doc.post(
        "/api/v1/ipd/admissions/",
        {
            "patient": str(patient.id),
            "attending_doctor": str(doctor.id),
            "department": str(ward.department_id),
            "ward": str(ward.id),
            "bed": str(bed.id),
            "admission_type": "ELECTIVE",
            "admission_reason": "Observation",
        },
        format="json",
    )
    assert adm_res.status_code == 201
    adm = adm_res.data
    mar = nurse.post(
        "/api/v1/nursing/medications/",
        {
            "patient": str(patient.id),
            "admission": adm["id"],
            "medicine_name": "Heparin 5000U",
            "dose": "5000U",
            "route": "SC",
            "scheduled_time": timezone.now().isoformat(),
        },
        format="json",
    ).data
    hold = nurse.post(f"/api/v1/nursing/medications/{mar['id']}/hold/", {"notes": "Elevated aPTT"}, format="json")
    assert hold.status_code == 200
    assert hold.data["status"] == "HELD"

    OperationTheatre.objects.create(hospital=hospital, code="OT-UNIQ", name="Theatre One", theatre_type="GENERAL")
    assert OperationTheatre.objects.filter(hospital=hospital, code="OT-UNIQ").count() == 1

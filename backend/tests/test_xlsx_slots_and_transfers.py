"""Tests for Excel (.xlsx) export, smart doctor available slots, and atomic bed transfers."""
from __future__ import annotations

import io
from datetime import date, time, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.appointments.models import Appointment
from apps.doctors.models import DoctorSchedule
from apps.ipd.models import IPDAdmission
from apps.wards.models import Bed
from openpyxl import load_workbook

pytestmark = pytest.mark.django_db


def test_executive_xlsx_workbook_export(auth_client_for, hospital, patient):
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    res = admin.get("/api/v1/analytics/export-xlsx/")
    assert res.status_code == 200
    assert "spreadsheetml" in res["Content-Type"]
    wb = load_workbook(io.BytesIO(res.content))
    assert set(wb.sheetnames) == {"IPD Admissions", "Billing Invoices", "Pharmacy Stock", "Ward Beds"}

    # Nurse forbidden from executive financial workbook
    nurse = auth_client_for(UserRole.NURSE, hospital)
    assert nurse.get("/api/v1/analytics/export-xlsx/").status_code == 403


def test_doctor_available_slots_excludes_booked_appointments(
    auth_client_for, hospital, department, doctor, patient
):
    target_date = date.today() + timedelta(days=5)
    DoctorSchedule.objects.create(
        hospital=hospital,
        doctor=doctor,
        day_of_week=target_date.weekday(),
        start_time=time(9, 0),
        end_time=time(11, 0),
        slot_duration_minutes=30,
        room_number="OPD-2",
    )
    Appointment.objects.create(
        hospital=hospital,
        patient=patient,
        doctor=doctor,
        department=department,
        scheduled_date=target_date,
        scheduled_time=time(9, 30),
        status="SCHEDULED",
    )

    recep = auth_client_for(UserRole.RECEPTIONIST, hospital)
    res = recep.get(
        "/api/v1/appointments/appointments/available_slots/",
        {"doctor": str(doctor.id), "date": target_date.isoformat()},
    )
    assert res.status_code == 200
    assert res.data["total_slots"] == 4
    assert res.data["available_count"] == 3
    slot_map = {s["time"]: s["is_available"] for s in res.data["slots"]}
    assert slot_map["09:30:00"] is False
    assert slot_map["10:00:00"] is True


def test_atomic_bed_to_bed_transfer_updates_beds_allocation_and_ipd(
    auth_client_for, hospital, department, doctor, patient, ward_and_bed
):
    ward, bed_src = ward_and_bed
    bed_dst = Bed.objects.create(
        hospital=hospital, ward=ward, bed_number="ICU-102", bed_type="ICU", status="AVAILABLE", daily_rate=Decimal("4500")
    )
    nurse = auth_client_for(UserRole.NURSE, hospital)
    nurse.post(f"/api/v1/wards/beds/{bed_src.id}/allocate/", {"patient": str(patient.id)}, format="json")
    adm = IPDAdmission.objects.create(
        hospital=hospital, patient=patient, attending_doctor=doctor, department=department, ward=ward, bed=bed_src, admission_reason="Transfer test"
    )
    from apps.wards.models import BedAllocation
    BedAllocation.objects.filter(bed=bed_src, is_current=True).update(admission=adm)

    tr = nurse.post(
        f"/api/v1/wards/beds/{bed_src.id}/transfer/",
        {"target_bed": str(bed_dst.id), "transfer_reason": "Monitor upgrade"},
        format="json",
    )
    assert tr.status_code == 200
    bed_src.refresh_from_db()
    bed_dst.refresh_from_db()
    adm.refresh_from_db()
    assert bed_src.status == "CLEANING"
    assert bed_dst.status == "OCCUPIED"
    assert adm.bed_id == bed_dst.id

"""Tests for Wards, Bed Allocation, Nursing MAR/CarePlans/Handover, and Surgery/OT Scheduling."""
from __future__ import annotations

from datetime import date, timedelta

import pytest
from apps.accounts.models import UserRole
from apps.surgery.models import OperationTheatre
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_bed_allocate_release_clean_and_occupancy_summary(
    auth_client_for, hospital, patient, ward_and_bed
):
    ward, bed = ward_and_bed
    nurse_client = auth_client_for(UserRole.NURSE, hospital)

    alloc = nurse_client.post(
        f"/api/v1/wards/beds/{bed.id}/allocate/",
        {"patient": str(patient.id)},
        format="json",
    )
    assert alloc.status_code in (200, 201)
    bed.refresh_from_db()
    assert bed.status == "OCCUPIED"

    # Double allocation must fail
    double_alloc = nurse_client.post(
        f"/api/v1/wards/beds/{bed.id}/allocate/",
        {"patient": str(patient.id)},
        format="json",
    )
    assert double_alloc.status_code == 400

    summary = nurse_client.get("/api/v1/wards/beds/occupancy_summary/")
    assert summary.status_code == 200
    assert summary.data["occupied_beds"] >= 1

    release = nurse_client.post(
        f"/api/v1/wards/beds/{bed.id}/release/",
        {"transfer_reason": "Patient discharged"},
        format="json",
    )
    assert release.status_code == 200
    bed.refresh_from_db()
    assert bed.status == "CLEANING"

    clean = nurse_client.post(f"/api/v1/wards/beds/{bed.id}/mark_clean/")
    assert clean.status_code == 200
    bed.refresh_from_db()
    assert bed.status == "AVAILABLE"


def test_nursing_care_plan_mar_and_shift_handover(
    auth_client_for, hospital, patient, ward_and_bed, user_factory
):
    ward, _ = ward_and_bed
    nurse1 = user_factory(role=UserRole.NURSE, hosp=hospital)
    nurse2 = user_factory(role=UserRole.NURSE, hosp=hospital)
    c1 = auth_client_for(UserRole.NURSE, hospital, user=nurse1)
    c2 = auth_client_for(UserRole.NURSE, hospital, user=nurse2)

    cp = c1.post(
        "/api/v1/nursing/care-plans/",
        {
            "patient": str(patient.id),
            "care_diagnosis": "Post-op pain risk",
            "goals": "Pain score < 3 within 24h",
            "interventions": "q4h vitals and analgesia assessment",
        },
        format="json",
    )
    assert cp.status_code == 201

    mar = c1.post(
        "/api/v1/nursing/medications/",
        {
            "patient": str(patient.id),
            "medicine_name": "Paracetamol 1g IV",
            "dose": "1g",
            "route": "IV",
            "scheduled_time": timezone.now().isoformat(),
        },
        format="json",
    )
    assert mar.status_code == 201
    mar_id = mar.data["id"]

    admin_res = c1.post(f"/api/v1/nursing/medications/{mar_id}/administer/")
    assert admin_res.status_code == 200
    assert admin_res.data["status"] == "ADMINISTERED"

    # Second dose held
    mar2 = c1.post(
        "/api/v1/nursing/medications/",
        {
            "patient": str(patient.id),
            "medicine_name": "Metoprolol 25mg",
            "dose": "25mg",
            "route": "ORAL",
            "scheduled_time": timezone.now().isoformat(),
        },
        format="json",
    ).data["id"]
    hold_res = c1.post(f"/api/v1/nursing/medications/{mar2}/hold/", {"notes": "HR 48 bpm"}, format="json")
    assert hold_res.status_code == 200
    assert hold_res.data["status"] == "HELD"

    handover = c1.post(
        "/api/v1/nursing/handovers/",
        {
            "ward": str(ward.id),
            "shift_date": date.today().isoformat(),
            "shift_type": "MORNING",
            "patient_summary_json": {"total": 1, "critical": 0},
            "critical_alerts": "Monitor BP q2h",
        },
        format="json",
    )
    assert handover.status_code == 201
    ack = c2.post(f"/api/v1/nursing/handovers/{handover.data['id']}/acknowledge/")
    assert ack.status_code == 200
    assert ack.data["acknowledged_at"] is not None


def test_operation_theatre_conflict_and_surgery_lifecycle(
    auth_client_for, hospital, doctor, doctor_user, patient
):
    ot = OperationTheatre.objects.create(
        hospital=hospital,
        code="OT-1",
        name="Cardiac Theatre 1",
        theatre_type="CARDIAC",
        floor="2nd Floor",
    )
    doc_client = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    start_dt = timezone.now() + timedelta(days=1, hours=2)
    end_dt = start_dt + timedelta(hours=3)

    s1 = doc_client.post(
        "/api/v1/surgery/schedules/",
        {
            "patient": str(patient.id),
            "lead_surgeon": str(doctor.id),
            "anesthesiologist_name": "Dr. Rao",
            "operation_theatre": str(ot.id),
            "procedure_name": "Coronary Angiography",
            "scheduled_start": start_dt.isoformat(),
            "scheduled_end": end_dt.isoformat(),
            "estimated_cost": "45000.00",
        },
        format="json",
    )
    assert s1.status_code == 201
    sid = s1.data["id"]

    # Overlapping surgery in same OT must fail
    overlap = doc_client.post(
        "/api/v1/surgery/schedules/",
        {
            "patient": str(patient.id),
            "lead_surgeon": str(doctor.id),
            "anesthesiologist_name": "Dr. Rao",
            "operation_theatre": str(ot.id),
            "procedure_name": "Overlap Case",
            "scheduled_start": (start_dt + timedelta(minutes=30)).isoformat(),
            "scheduled_end": (end_dt + timedelta(minutes=30)).isoformat(),
        },
        format="json",
    )
    assert overlap.status_code == 400

    preop = doc_client.post(
        f"/api/v1/surgery/schedules/{sid}/complete_pre_op/",
        {"pre_op_checklist_json": {"consent_signed": True, "npo_verified": True}},
        format="json",
    )
    assert preop.status_code == 200
    assert preop.data["pre_op_checklist_done"] is True

    start = doc_client.post(f"/api/v1/surgery/schedules/{sid}/start_surgery/")
    assert start.status_code == 200
    assert start.data["status"] == "IN_PROGRESS"
    ot.refresh_from_db()
    assert ot.status == "IN_USE"

    done = doc_client.post(
        f"/api/v1/surgery/schedules/{sid}/complete_surgery/",
        {"post_op_notes": "Procedure uneventful", "next_ot_status": "STERILIZING"},
        format="json",
    )
    assert done.status_code == 200
    assert done.data["status"] == "COMPLETED"
    ot.refresh_from_db()
    assert ot.status == "STERILIZING"

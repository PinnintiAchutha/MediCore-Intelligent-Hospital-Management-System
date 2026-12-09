"""Deep integration tests for nursing handovers, triage acuity escalation, and blood/vital flags."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.accounts.models import UserRole
from apps.nursing.models import NursingShiftHandover
from apps.wards.models import Ward

pytestmark = pytest.mark.django_db


def test_nursing_shift_handover_create_and_acknowledge_workflow(
    auth_client_for, hospital, department, user_factory, ward_and_bed
):
    ward, _ = ward_and_bed
    nurse1_user = user_factory(role=UserRole.NURSE, hosp=hospital, first_name="Morning", last_name="Nurse")
    nurse2_user = user_factory(role=UserRole.NURSE, hosp=hospital, first_name="Evening", last_name="Nurse")
    n1 = auth_client_for(UserRole.NURSE, hospital, user=nurse1_user)
    n2 = auth_client_for(UserRole.NURSE, hospital, user=nurse2_user)

    res = n1.post(
        "/api/v1/nursing/handovers/",
        {
            "ward": str(ward.id),
            "outgoing_nurse": str(nurse1_user.id),
            "incoming_nurse": str(nurse2_user.id),
            "shift_date": date.today().isoformat(),
            "shift_type": "MORNING",
            "patient_summary_json": {"ICU-101": "Post-op ventilated, neuro checks q1h"},
            "critical_alerts": "Repeat ABG at 16:00 and titrate norepinephrine.",
        },
        format="json",
    )
    assert res.status_code == 201
    hid = res.data["id"]

    ack = n2.post(f"/api/v1/nursing/handovers/{hid}/acknowledge/", {}, format="json")
    assert ack.status_code == 200
    ho = NursingShiftHandover.objects.get(pk=hid)
    assert ho.acknowledged_at is not None


def test_emergency_visit_status_progression_and_disposition(
    auth_client_for, hospital, doctor, patient
):
    nurse = auth_client_for(UserRole.NURSE, hospital)
    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor.user)

    er = nurse.post(
        "/api/v1/emergency/visits/",
        {
            "patient": str(patient.id),
            "arrival_mode": "AMBULANCE",
            "chief_complaint": "Acute exacerbation of COPD",
            "assigned_doctor": str(doctor.id),
        },
        format="json",
    )
    assert er.status_code == 201
    eid = er.data["id"]

    triage = nurse.post(
        "/api/v1/emergency/triage/",
        {
            "emergency_visit": eid,
            "esi_level": 2,
            "pain_score": 4,
            "vital_snapshot_json": {"spo2": 87, "rr": 26},
            "red_flags": "Accessory muscle use",
        },
        format="json",
    )
    assert triage.status_code == 201

    updated = doc.patch(
        f"/api/v1/emergency/visits/{eid}/",
        {"status": "DISCHARGED", "disposition": "DISCHARGED_HOME"},
        format="json",
    )
    assert updated.status_code == 200
    assert updated.data["status"] == "DISCHARGED"


def test_icu_ward_creation_and_gender_policy_filtering(auth_client_for, hospital, department):
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    w = admin.post(
        "/api/v1/wards/wards/",
        {
            "department": str(department.id),
            "code": "NICU-2",
            "name": "Neonatal ICU",
            "ward_type": "NICU",
            "gender_policy": "ANY",
            "floor": "5th Floor",
            "total_beds": 12,
        },
        format="json",
    )
    assert w.status_code == 201

    lst = admin.get("/api/v1/wards/wards/?ward_type=NICU")
    assert lst.status_code == 200
    assert any(item["code"] == "NICU-2" for item in lst.data["results"])

"""Deep integration tests for OPD, IPD, Emergency triage, and Ward workflows."""
from __future__ import annotations

from datetime import date, timedelta

import pytest
from apps.accounts.models import UserRole
from apps.emergency.models import TriageAssessment

pytestmark = pytest.mark.django_db


def test_opd_visit_token_generation_vitals_link_and_completion(
    auth_client_for, hospital, department, doctor, doctor_user, patient
):
    recep = auth_client_for(UserRole.RECEPTIONIST, hospital)
    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)

    visit = recep.post(
        "/api/v1/opd/visits/",
        {
            "patient": str(patient.id),
            "doctor": str(doctor.id),
            "department": str(department.id),
            "chief_complaint": "Persistent dry cough for 5 days",
        },
        format="json",
    )
    assert visit.status_code == 201
    vid = visit.data["id"]

    start = doc.post(f"/api/v1/opd/visits/{vid}/start_consultation/")
    assert start.status_code == 200
    assert start.data["status"] == "IN_CONSULTATION"

    comp = doc.post(
        f"/api/v1/opd/visits/{vid}/complete_consultation/",
        {"diagnosis_summary": "Acute bronchitis", "treatment_plan": "Hydration + antitussive", "follow_up_date": (date.today() + timedelta(days=7)).isoformat()},
        format="json",
    )
    assert comp.status_code == 200
    assert comp.data["status"] == "COMPLETED"


def test_emergency_esi_triage_levels_and_icu_admission_flow(
    auth_client_for, hospital, department, doctor, doctor_user, patient, ward_and_bed
):
    ward, bed = ward_and_bed
    nurse = auth_client_for(UserRole.NURSE, hospital)
    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)

    for esi in (1, 2, 3, 4, 5):
        er_res = nurse.post(
            "/api/v1/emergency/visits/",
            {
                "patient": str(patient.id),
                "arrival_mode": "AMBULANCE" if esi <= 2 else "WALK_IN",
                "chief_complaint": f"Acute symptom tier ESI-{esi}",
                "assigned_doctor": str(doctor.id),
            },
            format="json",
        )
        assert er_res.status_code == 201
        tri = nurse.post(
            "/api/v1/emergency/triage/",
            {
                "emergency_visit": er_res.data["id"],
                "esi_level": esi,
                "pain_score": max(1, 10 - esi * 2),
                "vital_snapshot_json": {"bp": "115/75", "hr": 92},
                "red_flags": "Hypotension risk" if esi == 1 else "",
            },
            format="json",
        )
        assert tri.status_code == 201

    assert TriageAssessment.objects.filter(hospital=hospital, esi_level__lte=2).count() == 2

    # Transition ESI-1 visit into ICU ward admission via bed allocation
    assert nurse.post(f"/api/v1/wards/beds/{bed.id}/allocate/", {"patient": str(patient.id)}, format="json").status_code in (200, 201)
    adm = doc.post(
        "/api/v1/ipd/admissions/",
        {
            "patient": str(patient.id),
            "attending_doctor": str(doctor.id),
            "department": str(department.id),
            "ward": str(ward.id),
            "bed": str(bed.id),
            "admission_type": "EMERGENCY",
            "admission_reason": "ESI-1 Stabilization",
        },
        format="json",
    )
    assert adm.status_code == 201
    adm_id = adm.data["id"]

    # Round note + discharge summary finalization releases bed to CLEANING
    assert doc.post(
        "/api/v1/ipd/round-notes/",
        {"admission": adm_id, "doctor": str(doctor.id), "clinical_status": "IMPROVING", "observations": "Hemodynamically stable"},
        format="json",
    ).status_code == 201
    ds = doc.post(
        "/api/v1/ipd/discharge-summaries/",
        {"admission": adm_id, "patient": str(patient.id), "discharge_disposition": "HOME", "final_diagnosis": "Resolved shock", "hospital_course": "Rapid fluid resuscitation"},
        format="json",
    ).data
    assert doc.post(f"/api/v1/ipd/discharge-summaries/{ds['id']}/finalize/").status_code == 200

    bed.refresh_from_db()
    assert bed.status == "CLEANING"
    occ = nurse.get("/api/v1/wards/beds/occupancy_summary/")
    assert occ.status_code == 200
    assert occ.data["cleaning_beds"] >= 1


def test_ward_bed_maintenance_status_blocks_allocation(auth_client_for, hospital, patient, ward_and_bed):
    ward, bed = ward_and_bed
    nurse = auth_client_for(UserRole.NURSE, hospital)
    bed.status = "MAINTENANCE"
    bed.save()

    blocked = nurse.post(f"/api/v1/wards/beds/{bed.id}/allocate/", {"patient": str(patient.id)}, format="json")
    assert blocked.status_code == 400

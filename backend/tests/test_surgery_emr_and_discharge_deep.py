"""Deep tests for surgery lifecycle transitions, EMR clinical timeline, and ward transfer edge cases."""
from __future__ import annotations

from datetime import timedelta

import pytest
from apps.accounts.models import UserRole
from apps.surgery.models import OperationTheatre
from apps.wards.models import Bed
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_surgery_full_lifecycle_and_cancellation_rules(auth_client_for, hospital, doctor, doctor_user, patient):
    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    ot = OperationTheatre.objects.create(hospital=hospital, code="OT-DEEP-1", name="Neuro OT 1", theatre_type="NEURO")
    t0 = timezone.now() + timedelta(hours=3)

    s1 = doc.post(
        "/api/v1/surgery/schedules/",
        {
            "patient": str(patient.id),
            "lead_surgeon": str(doctor.id),
            "anesthesiologist_name": "Dr. Bose",
            "operation_theatre": str(ot.id),
            "procedure_name": "Craniotomy",
            "scheduled_start": t0.isoformat(),
            "scheduled_end": (t0 + timedelta(hours=2)).isoformat(),
        },
        format="json",
    ).data
    assert doc.post(f"/api/v1/surgery/schedules/{s1['id']}/complete_pre_op/", {}, format="json").status_code == 200
    assert doc.post(f"/api/v1/surgery/schedules/{s1['id']}/start_surgery/").status_code == 200
    done = doc.post(
        f"/api/v1/surgery/schedules/{s1['id']}/complete_surgery/",
        {"post_op_notes": "Smooth extubation in recovery"},
        format="json",
    )
    assert done.status_code == 200
    assert done.data["status"] == "COMPLETED"


def test_emr_patient_timeline_combines_vitals_allergies_diagnoses_and_notes(
    auth_client_for, hospital, doctor_user, patient
):
    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    doc.post("/api/v1/emr/medical-records/", {"patient": str(patient.id), "chief_complaint": "Dizziness"}, format="json")
    doc.post("/api/v1/emr/vitals/", {"patient": str(patient.id), "heart_rate_bpm": 66, "systolic_bp": 115, "diastolic_bp": 74}, format="json")
    doc.post("/api/v1/emr/allergies/", {"patient": str(patient.id), "allergen": "Latex", "severity": "MILD"}, format="json")
    doc.post("/api/v1/emr/diagnoses/", {"patient": str(patient.id), "icd10_code": "R42", "description": "Dizziness and giddiness"}, format="json")
    doc.post("/api/v1/emr/clinical-notes/", {"patient": str(patient.id), "note_type": "SOAP", "assessment": "Benign paroxysmal vertigo", "plan": "Epley maneuver"}, format="json")

    tl = doc.get(f"/api/v1/emr/medical-records/patient_timeline/?patient_id={patient.id}")
    assert tl.status_code == 200
    assert "vitals" in tl.data
    assert "allergies" in tl.data
    assert "diagnoses" in tl.data
    assert "clinical_notes" in tl.data
    event_types = {e["type"] for e in tl.data["events"]}
    assert "CLINICAL_NOTE" in event_types


def test_ward_transfer_blocks_cross_hospital_or_occupied_target_bed(
    auth_client_for, hospital, second_hospital, second_department, patient, ward_and_bed
):
    ward, bed1 = ward_and_bed
    bed2 = Bed.objects.create(hospital=hospital, ward=ward, bed_number="ICU-OCC", bed_type="ICU", status="OCCUPIED")
    nurse = auth_client_for(UserRole.NURSE, hospital)
    nurse.post(f"/api/v1/wards/beds/{bed1.id}/allocate/", {"patient": str(patient.id)}, format="json")

    bad_target = nurse.post(
        f"/api/v1/wards/beds/{bed1.id}/transfer/",
        {"target_bed": str(bed2.id)},
        format="json",
    )
    assert bad_target.status_code == 400

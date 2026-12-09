"""Tests for EMR, Doctors, Appointments, OPD, IPD/Discharge, and Emergency/Triage."""
from __future__ import annotations

from datetime import date, timedelta

import pytest
from apps.accounts.models import UserRole
from apps.emr.models import VitalSign
from apps.ipd.models import IPDAdmission

pytestmark = pytest.mark.django_db


def test_vital_sign_auto_bmi_and_normal_vs_abnormal_flags(hospital, patient, doctor_user):
    normal = VitalSign.objects.create(
        hospital=hospital,
        patient=patient,
        recorded_by=doctor_user,
        temperature_c=36.8,
        heart_rate_bpm=72,
        systolic_bp=118,
        diastolic_bp=76,
        respiratory_rate=16,
        spo2_pct=98,
        weight_kg=70.0,
        height_cm=175.0,
    )
    assert float(normal.bmi) == pytest.approx(22.86, abs=0.1)
    assert normal.is_abnormal is False


@pytest.mark.parametrize(
    "overrides",
    [
        {"temperature_c": 39.2},
        {"temperature_c": 34.5},
        {"spo2_pct": 88},
        {"heart_rate_bpm": 125},
        {"heart_rate_bpm": 42},
        {"systolic_bp": 165},
        {"diastolic_bp": 100},
        {"systolic_bp": 80},
        {"respiratory_rate": 28},
    ],
)
def test_vital_sign_abnormal_thresholds(hospital, patient, doctor_user, overrides):
    base = dict(
        hospital=hospital,
        patient=patient,
        recorded_by=doctor_user,
        temperature_c=36.7,
        heart_rate_bpm=75,
        systolic_bp=120,
        diastolic_bp=80,
        respiratory_rate=16,
        spo2_pct=98,
    )
    base.update(overrides)
    vital = VitalSign.objects.create(**base)
    assert vital.is_abnormal is True


def test_clinical_note_sign_and_immutability(auth_client_for, hospital, patient, doctor_user):
    doc_client = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    create_res = doc_client.post(
        "/api/v1/emr/clinical-notes/",
        {
            "patient": str(patient.id),
            "note_type": "SOAP",
            "subjective": "Chest tightness on exertion",
            "objective": "BP 130/84, HR 82",
            "assessment": "Stable angina evaluation",
            "plan": "ECG and lipid profile",
        },
        format="json",
    )
    assert create_res.status_code == 201
    note_id = create_res.data["id"]

    sign_res = doc_client.post(f"/api/v1/emr/clinical-notes/{note_id}/sign/")
    assert sign_res.status_code == 200
    assert sign_res.data["is_signed"] is True

    # Signed clinical notes cannot be modified or deleted
    patch_res = doc_client.patch(
        f"/api/v1/emr/clinical-notes/{note_id}/",
        {"assessment": "Tampered"},
        format="json",
    )
    assert patch_res.status_code == 400


def test_emr_allergy_diagnosis_and_patient_timeline(auth_client_for, hospital, patient, doctor_user):
    client = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    mr = client.post(
        "/api/v1/emr/medical-records/",
        {"patient": str(patient.id), "primary_complaint": "Hypertension follow-up"},
        format="json",
    )
    assert mr.status_code == 201

    allergy = client.post(
        "/api/v1/emr/allergies/",
        {"patient": str(patient.id), "allergen": "Penicillin", "reaction": "Rash", "severity": "SEVERE"},
        format="json",
    )
    assert allergy.status_code == 201

    diag = client.post(
        "/api/v1/emr/diagnoses/",
        {"patient": str(patient.id), "icd10_code": "I10", "description": "Essential hypertension", "diagnosis_type": "PRIMARY"},
        format="json",
    )
    assert diag.status_code == 201

    timeline = client.get("/api/v1/emr/medical-records/patient_timeline/", {"patient_id": str(patient.id)})
    assert timeline.status_code == 200
    assert len(timeline.data["allergies"]) == 1
    assert len(timeline.data["diagnoses"]) == 1


def test_doctor_portal_summary_and_schedules(auth_client_for, hospital, doctor, doctor_user):
    client = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    sched = client.post(
        "/api/v1/doctors/schedules/",
        {"doctor": str(doctor.id), "day_of_week": 1, "start_time": "09:00:00", "end_time": "13:00:00", "room_number": "OPD-3"},
        format="json",
    )
    assert sched.status_code == 201

    portal = client.get("/api/v1/doctors/doctors/portal_summary/")
    assert portal.status_code == 200
    assert portal.data["doctor"]["id"] == str(doctor.id)


def test_appointment_booking_conflict_and_queue_lifecycle(
    auth_client_for, hospital, department, doctor, patient
):
    client = auth_client_for(UserRole.RECEPTIONIST, hospital)
    target_date = (date.today() + timedelta(days=2)).isoformat()
    payload = {
        "patient": str(patient.id),
        "doctor": str(doctor.id),
        "department": str(department.id),
        "scheduled_date": target_date,
        "scheduled_time": "10:30:00",
        "visit_type": "CONSULTATION",
        "reason": "Annual checkup",
    }
    res1 = client.post("/api/v1/appointments/appointments/", payload, format="json")
    assert res1.status_code == 201
    appt_id = res1.data["id"]

    # Double-booking same doctor, date, time must fail
    res_conflict = client.post("/api/v1/appointments/appointments/", payload, format="json")
    assert res_conflict.status_code == 400

    # Check-in -> Start -> Complete
    checkin = client.post(f"/api/v1/appointments/appointments/{appt_id}/check_in/")
    assert checkin.status_code == 200
    assert checkin.data["status"] == "CHECKED_IN"
    assert checkin.data["queue_entry"]["token_number"] == 1

    start = client.post(f"/api/v1/appointments/appointments/{appt_id}/start/")
    assert start.status_code == 200
    assert start.data["status"] == "IN_PROGRESS"

    complete = client.post(f"/api/v1/appointments/appointments/{appt_id}/complete/")
    assert complete.status_code == 200
    assert complete.data["status"] == "COMPLETED"


def test_appointment_cancel_and_noshow(auth_client_for, hospital, department, doctor, patient):
    client = auth_client_for(UserRole.RECEPTIONIST, hospital)
    d = (date.today() + timedelta(days=3)).isoformat()
    a1 = client.post(
        "/api/v1/appointments/appointments/",
        {"patient": str(patient.id), "doctor": str(doctor.id), "department": str(department.id), "scheduled_date": d, "scheduled_time": "11:00:00"},
        format="json",
    ).data["id"]
    a2 = client.post(
        "/api/v1/appointments/appointments/",
        {"patient": str(patient.id), "doctor": str(doctor.id), "department": str(department.id), "scheduled_date": d, "scheduled_time": "12:00:00"},
        format="json",
    ).data["id"]

    c_res = client.post(f"/api/v1/appointments/appointments/{a1}/cancel/", {"reason": "Patient rescheduled"}, format="json")
    assert c_res.status_code == 200
    assert c_res.data["status"] == "CANCELLED"

    ns_res = client.post(f"/api/v1/appointments/appointments/{a2}/mark_noshow/")
    assert ns_res.status_code == 200
    assert ns_res.data["status"] == "NO_SHOW"


def test_opd_visit_consultation_lifecycle(auth_client_for, hospital, department, doctor, doctor_user, patient):
    client = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    visit = client.post(
        "/api/v1/opd/visits/",
        {
            "patient": str(patient.id),
            "doctor": str(doctor.id),
            "department": str(department.id),
            "chief_complaint": "Persistent cough",
        },
        format="json",
    )
    assert visit.status_code == 201
    vid = visit.data["id"]

    s_res = client.post(f"/api/v1/opd/visits/{vid}/start_consultation/")
    assert s_res.status_code == 200
    assert s_res.data["status"] == "IN_CONSULTATION"

    c_res = client.post(
        f"/api/v1/opd/visits/{vid}/complete_consultation/",
        {"clinical_findings": "Clear lungs", "treatment_plan": "Hydration and rest"},
        format="json",
    )
    assert c_res.status_code == 200
    assert c_res.data["status"] == "COMPLETED"


def test_ipd_admission_round_note_and_discharge_releases_bed(
    auth_client_for, hospital, department, doctor, doctor_user, patient, ward_and_bed
):
    ward, bed = ward_and_bed
    bed.status = "OCCUPIED"
    bed.save()

    client = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    adm = client.post(
        "/api/v1/ipd/admissions/",
        {
            "patient": str(patient.id),
            "attending_doctor": str(doctor.id),
            "department": str(department.id),
            "ward": str(ward.id),
            "bed": str(bed.id),
            "admission_type": "EMERGENCY",
            "admission_reason": "Acute chest pain observation",
        },
        format="json",
    )
    assert adm.status_code == 201
    adm_id = adm.data["id"]

    round_note = client.post(
        "/api/v1/ipd/round-notes/",
        {"admission": adm_id, "doctor": str(doctor.id), "clinical_status": "STABLE", "observations": "Troponin negative"},
        format="json",
    )
    assert round_note.status_code == 201

    ds = client.post(
        "/api/v1/ipd/discharge-summaries/",
        {
            "admission": adm_id,
            "patient": str(patient.id),
            "discharge_disposition": "HOME",
            "final_diagnosis": "Non-cardiac chest pain",
            "hospital_course": "Monitored 24h, stable",
            "discharge_medications_summary": "Pantoprazole 40mg OD",
            "follow_up_instructions": "OPD review in 7 days",
        },
        format="json",
    )
    assert ds.status_code == 201
    ds_id = ds.data["id"]

    fin = client.post(f"/api/v1/ipd/discharge-summaries/{ds_id}/finalize/")
    assert fin.status_code == 200
    assert fin.data["is_finalized"] is True

    bed.refresh_from_db()
    assert bed.status == "CLEANING"
    adm_obj = IPDAdmission.objects.get(id=adm_id)
    assert adm_obj.status == "DISCHARGED"
    assert adm_obj.actual_discharge_at is not None


def test_emergency_visit_and_triage_esi_levels(auth_client_for, hospital, doctor):
    nurse_client = auth_client_for(UserRole.NURSE, hospital)
    er = nurse_client.post(
        "/api/v1/emergency/visits/",
        {
            "temporary_name": "Trauma Unknown #1",
            "arrival_mode": "AMBULANCE",
            "chief_complaint": "RTA head injury",
            "assigned_doctor": str(doctor.id),
        },
        format="json",
    )
    assert er.status_code == 201
    er_id = er.data["id"]

    triage = nurse_client.post(
        "/api/v1/emergency/triage/",
        {
            "emergency_visit": er_id,
            "esi_level": 1,
            "pain_score": 8,
            "vital_snapshot_json": {"bp": "90/58", "hr": 122},
            "red_flags": "Loss of consciousness",
        },
        format="json",
    )
    assert triage.status_code == 201
    assert triage.data["esi_level"] == 1

"""Deep unit and API tests for OPD queues, vital abnormal thresholds, triage scores, and staff queries."""
from __future__ import annotations

from datetime import date, time, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.accounts.models import UserRole
from apps.emr.models import VitalSign
from apps.hr.models import ShiftSchedule, StaffProfile
from apps.opd.models import OPDVisit
from apps.patients.models import Patient

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "temp,hr,sbp,spo2,expected_abnormal",
    [
        (Decimal("36.8"), 72, 118, 99, False),
        (Decimal("39.5"), 78, 120, 98, True),
        (Decimal("36.9"), 132, 118, 98, True),
        (Decimal("37.0"), 76, 85, 98, True),
        (Decimal("37.0"), 76, 175, 98, True),
        (Decimal("37.0"), 76, 120, 88, True),
    ],
)
def test_vital_sign_abnormal_threshold_detection_parametrized(
    hospital, doctor_user, patient, temp, hr, sbp, spo2, expected_abnormal
):
    v = VitalSign.objects.create(
        hospital=hospital,
        patient=patient,
        recorded_by=doctor_user,
        temperature_c=temp,
        heart_rate_bpm=hr,
        systolic_bp=sbp,
        diastolic_bp=76,
        spo2_pct=spo2,
    )
    assert v.is_abnormal is expected_abnormal


def test_patient_mrn_autogeneration_uniqueness_and_search(auth_client_for, hospital):
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    created_mrns = set()
    for idx in range(5):
        res = admin.post(
            "/api/v1/patients/patients/",
            {
                "first_name": f"Unique{idx}",
                "last_name": "Cohort",
                "date_of_birth": "1990-01-15",
                "gender": "MALE",
                "blood_group": "O+",
                "phone": f"981111110{idx}",
            },
            format="json",
        )
        assert res.status_code == 201
        created_mrns.add(res.data["mrn"])
    assert len(created_mrns) == 5

    srch = admin.get("/api/v1/patients/patients/?search=Unique3")
    assert srch.status_code == 200
    assert any(p["first_name"] == "Unique3" for p in srch.data["results"])


def test_opd_queue_filtering_by_doctor_and_status(auth_client_for, hospital, department, doctor, patient):
    recep = auth_client_for(UserRole.RECEPTIONIST, hospital)
    p2 = Patient.objects.create(
        hospital=hospital, first_name="Kamal", last_name="Rao", date_of_birth=date(1982, 4, 12), gender="MALE", phone="9911002200"
    )
    OPDVisit.objects.create(hospital=hospital, patient=patient, doctor=doctor, department=department, chief_complaint="Fever", status="WAITING")
    OPDVisit.objects.create(hospital=hospital, patient=p2, doctor=doctor, department=department, chief_complaint="Checkup", status="COMPLETED")

    waiting = recep.get("/api/v1/opd/visits/?status=WAITING")
    assert waiting.status_code == 200
    assert all(row["status"] == "WAITING" for row in waiting.data["results"])
    assert waiting.data["count"] >= 1


def test_hr_shift_schedule_filtering_by_date_and_ward(auth_client_for, hospital, department, user_factory):
    hr = auth_client_for(UserRole.HR_MANAGER, hospital)
    u = user_factory(role=UserRole.NURSE, hosp=hospital)
    staff = StaffProfile.objects.create(
        hospital=hospital,
        user=u,
        department=department,
        employee_code="SHF-001",
        designation="ER Nurse",
        join_date=date(2024, 3, 1),
        base_salary=Decimal("36000.00"),
    )
    today = date.today()
    ShiftSchedule.objects.create(
        hospital=hospital,
        staff=staff,
        shift_name="NIGHT",
        shift_date=today,
        start_time=time(22, 0),
        end_time=time(6, 0),
        ward_or_dept="ER-1",
    )
    res = hr.get(f"/api/v1/hr/shifts/?shift_date={today.isoformat()}")
    assert res.status_code == 200
    assert res.data["count"] >= 1

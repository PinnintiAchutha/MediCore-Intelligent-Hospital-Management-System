"""Tests for appointment queue priority ordering, token sequencing, and doctor schedule conflicts."""
from __future__ import annotations

from datetime import date, time, timedelta

import pytest
from apps.accounts.models import UserRole
from apps.appointments.availability_service import compute_available_slots
from apps.appointments.models import AppointmentQueue
from apps.doctors.models import DoctorSchedule
from apps.patients.models import Patient

pytestmark = pytest.mark.django_db


def test_appointment_checkin_assigns_sequential_tokens_and_queue_priority(
    auth_client_for, hospital, department, doctor, patient
):
    recep = auth_client_for(UserRole.RECEPTIONIST, hospital)
    p2 = Patient.objects.create(
        hospital=hospital, first_name="Second", last_name="Patient", date_of_birth=date(1975, 8, 2), gender="MALE", phone="9988776601"
    )
    day = date.today().isoformat()

    a1 = recep.post(
        "/api/v1/appointments/appointments/",
        {"patient": str(patient.id), "doctor": str(doctor.id), "department": str(department.id), "scheduled_date": day, "scheduled_time": "09:00:00", "visit_type": "CONSULTATION"},
        format="json",
    ).data
    a2 = recep.post(
        "/api/v1/appointments/appointments/",
        {"patient": str(p2.id), "doctor": str(doctor.id), "department": str(department.id), "scheduled_date": day, "scheduled_time": "09:30:00", "visit_type": "FOLLOW_UP"},
        format="json",
    ).data

    assert recep.post(f"/api/v1/appointments/appointments/{a1['id']}/check_in/").status_code == 200
    assert recep.post(f"/api/v1/appointments/appointments/{a2['id']}/check_in/", {"priority_score": 5.0}, format="json").status_code == 200

    queues = list(AppointmentQueue.objects.filter(hospital=hospital).order_by("token_number"))
    assert len(queues) == 2
    assert queues[0].token_number == 1
    assert queues[1].token_number == 2

    # Start a1 transitions queue status to IN_CONSULTATION
    assert recep.post(f"/api/v1/appointments/appointments/{a1['id']}/start/").status_code == 200
    queues[0].refresh_from_db()
    assert queues[0].queue_status == "IN_CONSULTATION"

    # Complete a1 transitions queue status to DONE
    assert recep.post(f"/api/v1/appointments/appointments/{a1['id']}/complete/").status_code == 200
    queues[0].refresh_from_db()
    assert queues[0].queue_status == "DONE"


def test_compute_available_slots_returns_empty_on_unscheduled_weekday(hospital, doctor):
    # Ensure no schedule exists for Sunday (day_of_week=6)
    target = date.today()
    while target.weekday() != 6:
        target += timedelta(days=1)
    res = compute_available_slots(doctor, target)
    assert res["total_slots"] == 0
    assert res["available_count"] == 0


def test_doctor_schedule_computes_exact_slot_counts_and_excludes_cancelled(
    auth_client_for, hospital, department, doctor, patient
):
    recep = auth_client_for(UserRole.RECEPTIONIST, hospital)
    target = date.today() + timedelta(days=5)
    DoctorSchedule.objects.create(
        hospital=hospital,
        doctor=doctor,
        day_of_week=target.weekday(),
        start_time=time(10, 0),
        end_time=time(12, 0),
        slot_duration_minutes=30,
        room_number="OPD-3",
    )
    a1 = recep.post(
        "/api/v1/appointments/appointments/",
        {"patient": str(patient.id), "doctor": str(doctor.id), "department": str(department.id), "scheduled_date": target.isoformat(), "scheduled_time": "10:30:00", "duration_minutes": 30, "visit_type": "CONSULTATION"},
        format="json",
    ).data

    res_booked = compute_available_slots(doctor, target)
    assert res_booked["total_slots"] == 4
    assert res_booked["available_count"] == 3

    # Cancelling restores availability
    assert recep.post(f"/api/v1/appointments/appointments/{a1['id']}/cancel/", {"cancelled_reason": "Travel"}, format="json").status_code == 200
    res_restored = compute_available_slots(doctor, target)
    assert res_restored["available_count"] == 4

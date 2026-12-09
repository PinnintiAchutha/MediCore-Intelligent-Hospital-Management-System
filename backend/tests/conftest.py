"""Shared Pytest fixtures and factories for MediCore backend tests."""
from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from apps.accounts.models import User, UserRole
from apps.doctors.models import Doctor
from apps.hospitals.models import Department, Hospital
from apps.patients.models import Patient
from apps.wards.models import Bed, Ward
from rest_framework.test import APIClient


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


@pytest.fixture
def hospital(db) -> Hospital:
    return Hospital.objects.create(
        code="TEST-H1",
        name="MediCore Central Test Hospital",
        license_number="LIC-TEST-001",
        hospital_type="GENERAL",
        address="100 Medical Ave",
        city="Bengaluru",
        state="Karnataka",
        country="India",
        phone="+91-80-1000-2000",
        email="central@test.medicore.local",
        bed_capacity=200,
        icu_capacity=40,
    )


@pytest.fixture
def second_hospital(db) -> Hospital:
    return Hospital.objects.create(
        code="TEST-H2",
        name="MediCore North Test Hospital",
        license_number="LIC-TEST-002",
        hospital_type="SPECIALTY",
        address="200 Health Blvd",
        city="Pune",
        state="Maharashtra",
        country="India",
        phone="+91-20-3000-4000",
        email="north@test.medicore.local",
        bed_capacity=120,
        icu_capacity=20,
    )


@pytest.fixture
def department(hospital: Hospital) -> Department:
    return Department.objects.create(
        hospital=hospital,
        code="CARD",
        name="Cardiology",
        department_type="CLINICAL",
        head_name="Dr. Priya Nair",
        floor="3rd Floor",
    )


@pytest.fixture
def second_department(second_hospital: Hospital) -> Department:
    return Department.objects.create(
        hospital=second_hospital,
        code="ORTHO",
        name="Orthopedics",
        department_type="SURGICAL",
    )


@pytest.fixture
def user_factory(hospital: Hospital):
    counter = {"n": 0}

    def _create(role: str = UserRole.DOCTOR, hosp: Hospital | None = hospital, **kwargs) -> User:
        counter["n"] += 1
        idx = counter["n"]
        email = kwargs.pop("email", f"{role}_{idx}@test.medicore.local")
        password = kwargs.pop("password", "TestPass@2026!")
        first_name = kwargs.pop("first_name", role.title().replace("_", " "))
        last_name = kwargs.pop("last_name", f"User{idx}")
        return User.objects.create_user(
            email=email,
            password=password,
            role=role,
            hospital=hosp,
            first_name=first_name,
            last_name=last_name,
            **kwargs,
        )

    return _create


@pytest.fixture
def auth_client_for(api_client: APIClient, user_factory):
    def _make(role: str = UserRole.HOSPITAL_ADMIN, hosp: Hospital | None = None, user: User | None = None):
        if user is None:
            kwargs = {} if hosp is None else {"hosp": hosp}
            user = user_factory(role=role, **kwargs)
        client = APIClient()
        client.force_authenticate(user=user)
        client.user = user
        return client

    return _make


@pytest.fixture
def doctor_user(user_factory, hospital: Hospital) -> User:
    return user_factory(role=UserRole.DOCTOR, hosp=hospital, first_name="Dr. Arjun", last_name="Mehta")


@pytest.fixture
def doctor(hospital: Hospital, department: Department, doctor_user: User) -> Doctor:
    return Doctor.objects.create(
        hospital=hospital,
        user=doctor_user,
        department=department,
        license_number="MCI-998877",
        specialization="Cardiology",
        qualification="MD, DM",
        consultation_fee=Decimal("800.00"),
        experience_years=12,
    )


@pytest.fixture
def patient_user(user_factory, hospital: Hospital) -> User:
    return user_factory(role=UserRole.PATIENT, hosp=hospital, first_name="Rohan", last_name="Verma")


@pytest.fixture
def patient(hospital: Hospital, patient_user: User) -> Patient:
    return Patient.objects.create(
        hospital=hospital,
        user=patient_user,
        first_name="Rohan",
        last_name="Verma",
        date_of_birth=date(1988, 5, 14),
        gender="MALE",
        blood_group="O+",
        phone="+91-9876543210",
        email="rohan.verma@example.com",
        city="Bengaluru",
        national_id_encrypted="ID-9988-7766",
    )


@pytest.fixture
def ward_and_bed(hospital: Hospital, department: Department) -> tuple[Ward, Bed]:
    ward = Ward.objects.create(
        hospital=hospital,
        department=department,
        code="ICU-1",
        name="Cardiac ICU",
        ward_type="ICU",
        floor="4th Floor",
        total_beds=10,
    )
    bed = Bed.objects.create(
        hospital=hospital,
        ward=ward,
        bed_number="ICU-101",
        bed_type="ICU",
        status="AVAILABLE",
        daily_rate=Decimal("4500.00"),
    )
    return ward, bed

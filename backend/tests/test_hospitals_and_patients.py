"""Tests for Multi-Hospital, Departments, System Config, Patients, Documents, and Patient Portal."""
from __future__ import annotations

import pytest
from apps.accounts.models import UserRole
from apps.hospitals.models import Department, SystemConfiguration
from apps.patients.models import Patient
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status

pytestmark = pytest.mark.django_db


def test_super_admin_can_create_hospital_while_hospital_admin_cannot(auth_client_for, hospital):
    super_client = auth_client_for(UserRole.SUPER_ADMIN, hospital)
    res = super_client.post(
        "/api/v1/hospitals/hospitals/",
        {
            "code": "MC-SOUTH",
            "name": "MediCore South Clinic",
            "license_number": "LIC-SOUTH-01",
            "hospital_type": "CLINIC",
            "address": "42 South Road",
            "city": "Chennai",
            "state": "TN",
            "phone": "+91-44-1111-2222",
            "email": "south@medicore.local",
            "bed_capacity": 60,
            "icu_capacity": 10,
        },
        format="json",
    )
    assert res.status_code == status.HTTP_201_CREATED

    admin_client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    denied = admin_client.post(
        "/api/v1/hospitals/hospitals/",
        {
            "code": "MC-ILLEGAL",
            "name": "Unauthorized",
            "license_number": "LIC-X",
            "address": "X",
            "city": "X",
            "state": "X",
            "phone": "123",
            "email": "x@x.com",
        },
        format="json",
    )
    assert denied.status_code == status.HTTP_403_FORBIDDEN


def test_hospital_tenant_isolation_for_departments_and_patients(
    auth_client_for, hospital, second_hospital, department, second_department, patient
):
    Patient.objects.create(
        hospital=second_hospital,
        first_name="Other",
        last_name="HospitalPatient",
        date_of_birth="1992-01-01",
        gender="FEMALE",
        phone="9998887776",
    )
    h1_client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    depts = h1_client.get("/api/v1/hospitals/departments/")
    assert depts.status_code == 200
    assert all(str(d["hospital"]) == str(hospital.id) for d in depts.data["results"])

    pts = h1_client.get("/api/v1/patients/patients/")
    assert pts.status_code == 200
    assert all(str(p["hospital"]) == str(hospital.id) for p in pts.data["results"])


def test_hospital_overview_and_department_crud(auth_client_for, hospital):
    client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    ov = client.get(f"/api/v1/hospitals/hospitals/{hospital.id}/overview/")
    assert ov.status_code == 200
    assert ov.data["code"] == hospital.code

    dept = client.post(
        "/api/v1/hospitals/departments/",
        {"code": "NEUR", "name": "Neurology", "department_type": "CLINICAL", "floor": "5th"},
        format="json",
    )
    assert dept.status_code == 201
    assert Department.objects.filter(hospital=hospital, code="NEUR").exists()


def test_system_configuration_redacts_sensitive_values(auth_client_for, hospital):
    SystemConfiguration.objects.create(
        hospital=hospital,
        key="smtp_password",
        value_json={"secret": "super-secret-value"},
        category="NOTIFICATIONS",
        is_sensitive=True,
    )
    SystemConfiguration.objects.create(
        hospital=hospital,
        key="default_slot_minutes",
        value_json={"minutes": 20},
        category="CLINICAL",
        is_sensitive=False,
    )
    client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    res = client.get("/api/v1/hospitals/configurations/")
    assert res.status_code == 200
    by_key = {row["key"]: row for row in res.data["results"]}
    assert by_key["smtp_password"]["value_json"] == {"redacted": True}
    assert by_key["default_slot_minutes"]["value_json"] == {"minutes": 20}


def test_patient_registration_auto_mrn_and_encrypted_national_id(auth_client_for, hospital):
    client = auth_client_for(UserRole.RECEPTIONIST, hospital)
    res = client.post(
        "/api/v1/patients/patients/",
        {
            "first_name": "Kavya",
            "last_name": "Menon",
            "date_of_birth": "1995-03-22",
            "gender": "FEMALE",
            "blood_group": "A+",
            "phone": "+91-9811122233",
            "national_id": "GOVT-1122-3344",
        },
        format="json",
    )
    assert res.status_code == 201
    assert res.data["mrn"].startswith("MRN-")
    assert res.data["masked_national_id"].endswith("3344")
    db_obj = Patient.objects.get(id=res.data["id"])
    assert db_obj.national_id_encrypted.startswith("enc::")


def test_patient_document_upload_validation_and_persistence(auth_client_for, hospital, patient):
    client = auth_client_for(UserRole.DOCTOR, hospital)
    file_obj = SimpleUploadedFile("discharge.pdf", b"%PDF-1.4\nSample", content_type="application/pdf")
    res = client.post(
        "/api/v1/patients/documents/",
        {
            "patient": str(patient.id),
            "document_type": "DISCHARGE_SUMMARY",
            "title": "Previous Discharge Summary",
            "file": file_obj,
        },
        format="multipart",
    )
    assert res.status_code == 201

    bad_file = SimpleUploadedFile("bad.sh", b"#!/bin/sh", content_type="text/plain")
    bad_res = client.post(
        "/api/v1/patients/documents/",
        {
            "patient": str(patient.id),
            "document_type": "OTHER",
            "title": "Script",
            "file": bad_file,
        },
        format="multipart",
    )
    assert bad_res.status_code == 400


def test_patient_portal_summary_and_isolation(auth_client_for, hospital, patient, patient_user, user_factory):
    # Another patient cannot view Rohan's record
    other_patient_user = user_factory(role=UserRole.PATIENT, hosp=hospital, email="otherp@test.local")
    Patient.objects.create(
        hospital=hospital,
        user=other_patient_user,
        first_name="Other",
        last_name="Patient",
        date_of_birth="1991-02-02",
        gender="FEMALE",
        phone="8887776665",
    )
    other_client = auth_client_for(UserRole.PATIENT, hospital, user=other_patient_user)
    list_res = other_client.get("/api/v1/patients/patients/")
    assert list_res.status_code == 200
    assert all(p["id"] != str(patient.id) for p in list_res.data["results"])

    rohan_client = auth_client_for(UserRole.PATIENT, hospital, user=patient_user)
    summary = rohan_client.get("/api/v1/patients/patients/portal_summary/")
    assert summary.status_code == 200
    assert summary.data["patient"]["mrn"] == patient.mrn

    my_prof = rohan_client.get("/api/v1/patients/patients/my_profile/")
    assert my_prof.status_code == 200
    assert my_prof.data["id"] == str(patient.id)


@pytest.mark.parametrize(
    "role,can_write",
    [
        (UserRole.RECEPTIONIST, True),
        (UserRole.DOCTOR, True),
        (UserRole.NURSE, True),
        (UserRole.HOSPITAL_ADMIN, True),
        (UserRole.PHARMACIST, False),
        (UserRole.LAB_TECH, False),
        (UserRole.ACCOUNTANT, False),
        (UserRole.PATIENT, False),
    ],
)
def test_patient_registration_rbac(auth_client_for, hospital, role, can_write):
    client = auth_client_for(role, hospital)
    res = client.post(
        "/api/v1/patients/patients/",
        {
            "first_name": "Rbac",
            "last_name": "Patient",
            "date_of_birth": "1990-01-01",
            "gender": "OTHER",
            "phone": "9990001112",
        },
        format="json",
    )
    if can_write:
        assert res.status_code == 201
    else:
        assert res.status_code == 403

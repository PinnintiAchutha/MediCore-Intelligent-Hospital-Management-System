"""Pagination, search, filter, ordering, soft-delete, and query efficiency tests across endpoints."""
from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.hospitals.models import Department
from apps.laboratory.models import LabTestCatalog
from apps.patients.models import Patient
from apps.pharmacy.models import Medicine

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/v1/hospitals/hospitals/",
        "/api/v1/hospitals/departments/",
        "/api/v1/patients/patients/",
        "/api/v1/doctors/doctors/",
        "/api/v1/appointments/appointments/",
        "/api/v1/opd/visits/",
        "/api/v1/ipd/admissions/",
        "/api/v1/emergency/visits/",
        "/api/v1/wards/wards/",
        "/api/v1/wards/beds/",
        "/api/v1/pharmacy/medicines/",
        "/api/v1/pharmacy/prescriptions/",
        "/api/v1/laboratory/orders/",
        "/api/v1/radiology/orders/",
        "/api/v1/billing/invoices/",
        "/api/v1/insurance/claims/",
        "/api/v1/inventory/items/",
        "/api/v1/hr/staff/",
        "/api/v1/surgery/schedules/",
        "/api/v1/notifications/",
        "/api/v1/audit/logs/",
    ],
)
def test_major_list_endpoints_return_paginated_envelope_for_admin(auth_client_for, hospital, endpoint):
    admin = auth_client_for(UserRole.SUPER_ADMIN, hospital)
    res = admin.get(f"{endpoint}?page=1&page_size=5")
    assert res.status_code == 200
    assert "results" in res.data
    assert "count" in res.data


def test_patient_search_ordering_and_soft_delete_isolation(auth_client_for, hospital):
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    p1 = Patient.objects.create(
        hospital=hospital, first_name="Aarav", last_name="Zebra", date_of_birth=date(1990, 1, 1), gender="MALE", phone="9111111111"
    )
    p2 = Patient.objects.create(
        hospital=hospital, first_name="Bina", last_name="Alpha", date_of_birth=date(1995, 2, 2), gender="FEMALE", phone="9222222222"
    )

    search_res = admin.get("/api/v1/patients/patients/?search=Zebra")
    assert search_res.status_code == 200
    ids = [row["id"] for row in search_res.data["results"]]
    assert str(p1.id) in ids and str(p2.id) not in ids

    ordered = admin.get("/api/v1/patients/patients/?ordering=last_name")
    assert ordered.status_code == 200
    last_names = [row["last_name"] for row in ordered.data["results"]]
    assert last_names.index("Alpha") < last_names.index("Zebra")

    # Soft delete hides record from normal list but allows include_inactive=true
    del_res = admin.delete(f"/api/v1/patients/patients/{p1.id}/")
    assert del_res.status_code in (200, 204)
    active_ids = [row["id"] for row in admin.get("/api/v1/patients/patients/").data["results"]]
    assert str(p1.id) not in active_ids

    with_inactive = [row["id"] for row in admin.get("/api/v1/patients/patients/?include_inactive=true").data["results"]]
    assert str(p1.id) in with_inactive


def test_pharmacy_low_stock_and_lab_catalog_filters(auth_client_for, hospital):
    pharm = auth_client_for(UserRole.PHARMACIST, hospital)
    Medicine.objects.create(hospital=hospital, sku="FLT-LOW", name="Insulin Lispro", current_stock=3, reorder_level=15, unit_price=Decimal("450"))
    Medicine.objects.create(hospital=hospital, sku="FLT-OK", name="Metformin 500", current_stock=200, reorder_level=20, unit_price=Decimal("4"))

    low_res = pharm.get("/api/v1/pharmacy/medicines/low_stock/")
    assert low_res.status_code == 200
    skus = [m["sku"] for m in low_res.data["results"]]
    assert "FLT-LOW" in skus and "FLT-OK" not in skus

    LabTestCatalog.objects.create(hospital=hospital, code="FIL-TSH", name="Thyroid Stimulating Hormone", category="ENDOCRINE", price=Decimal("550"))
    cat_res = pharm.get("/api/v1/laboratory/catalog/?search=Thyroid")
    assert cat_res.status_code in (200, 403)


def test_patient_list_query_count_bounded_under_scale(auth_client_for, hospital, django_assert_max_num_queries):
    for idx in range(25):
        Patient.objects.create(
            hospital=hospital,
            first_name=f"Perf{idx}",
            last_name="Benchmark",
            date_of_birth=date(1985, 3, 10),
            gender="OTHER",
            phone=f"990000{idx:04d}",
        )
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    with django_assert_max_num_queries(12):
        res = admin.get("/api/v1/patients/patients/?page_size=25")
        assert res.status_code == 200
        assert len(res.data["results"]) == 25


def test_department_filter_by_type_works_accurately(auth_client_for, hospital):
    Department.objects.create(hospital=hospital, code="SURG-X", name="Neurosurgery", department_type="SURGICAL")
    Department.objects.create(hospital=hospital, code="DIAG-X", name="Pathology", department_type="DIAGNOSTIC")
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)

    res = admin.get("/api/v1/hospitals/departments/?department_type=DIAGNOSTIC")
    assert res.status_code == 200
    codes = [d["code"] for d in res.data["results"]]
    assert "DIAG-X" in codes and "SURG-X" not in codes

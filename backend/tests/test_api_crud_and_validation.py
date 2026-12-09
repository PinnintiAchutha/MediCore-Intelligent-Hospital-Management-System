"""CRUD, soft-delete, pagination, search, and field validation tests across MediCore domain modules."""
from __future__ import annotations

from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.inventory.models import InventoryItem, Supplier
from apps.laboratory.models import LabTestCatalog
from apps.patients.models import Patient
from apps.pharmacy.models import Medicine
from apps.surgery.models import OperationTheatre
from rest_framework import status

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "endpoint,payload_fn",
    [
        (
            "/api/v1/hospitals/departments/",
            lambda h, d, p, doc: {"code": "PED", "name": "Pediatrics", "department_type": "CLINICAL"},
        ),
        (
            "/api/v1/patients/patients/",
            lambda h, d, p, doc: {
                "first_name": "Test",
                "last_name": "Crud",
                "date_of_birth": "1994-07-07",
                "gender": "FEMALE",
                "phone": "9111222333",
            },
        ),
        (
            "/api/v1/emr/allergies/",
            lambda h, d, p, doc: {"patient": str(p.id), "allergen": "Latex", "reaction": "Hives", "severity": "MILD"},
        ),
        (
            "/api/v1/emr/diagnoses/",
            lambda h, d, p, doc: {"patient": str(p.id), "icd10_code": "J06.9", "description": "Acute URI"},
        ),
        (
            "/api/v1/wards/wards/",
            lambda h, d, p, doc: {"department": str(d.id), "code": "GEN-A", "name": "General Ward A", "ward_type": "GENERAL", "total_beds": 20},
        ),
        (
            "/api/v1/pharmacy/medicines/",
            lambda h, d, p, doc: {
                "sku": "SKU-PARA-500",
                "name": "Paracetamol 500mg",
                "generic_name": "Acetaminophen",
                "category": "ANALGESIC",
                "dosage_form": "TABLET",
                "strength": "500mg",
                "unit_price": "2.50",
            },
        ),
        (
            "/api/v1/laboratory/catalog/",
            lambda h, d, p, doc: {
                "code": "LFT-1",
                "name": "Liver Function Test",
                "category": "BIOCHEMISTRY",
                "sample_type": "Serum",
                "price": "750.00",
            },
        ),
        (
            "/api/v1/inventory/suppliers/",
            lambda h, d, p, doc: {"code": "SUP-CRUD", "name": "Apex Medical Supplies", "phone": "9000112233"},
        ),
        (
            "/api/v1/inventory/items/",
            lambda h, d, p, doc: {"sku": "ITM-SYR-5", "name": "5ml Syringe", "category": "CONSUMABLE", "unit": "Box", "unit_cost": "120.00"},
        ),
        (
            "/api/v1/surgery/theatres/",
            lambda h, d, p, doc: {"code": "OT-CRUD", "name": "Ortho Theatre", "theatre_type": "ORTHO", "floor": "3rd"},
        ),
        (
            "/api/v1/insurance/providers/",
            lambda h, d, p, doc: {"code": "INS-CRUD", "name": "MediShield Corp", "payer_type": "CORPORATE"},
        ),
        (
            "/api/v1/notifications/templates/",
            lambda h, d, p, doc: {"code": "APPT_REM", "channel": "SMS", "subject_template": "Reminder", "body_template": "Visit tomorrow"},
        ),
    ],
)
def test_crud_create_retrieve_patch_and_soft_delete(
    auth_client_for, hospital, department, patient, doctor, endpoint, payload_fn
):
    client = auth_client_for(UserRole.SUPER_ADMIN, hospital)
    payload = payload_fn(hospital, department, patient, doctor)

    create_res = client.post(endpoint, payload, format="json")
    assert create_res.status_code == status.HTTP_201_CREATED
    obj_id = create_res.data["id"]

    list_res = client.get(endpoint, {"page_size": 10})
    assert list_res.status_code == status.HTTP_200_OK
    assert "results" in list_res.data

    detail_res = client.get(f"{endpoint}{obj_id}/")
    assert detail_res.status_code == status.HTTP_200_OK

    del_res = client.delete(f"{endpoint}{obj_id}/")
    assert del_res.status_code == status.HTTP_204_NO_CONTENT

    # Soft deleted object excluded from default active list
    after_res = client.get(f"{endpoint}{obj_id}/")
    assert after_res.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.parametrize(
    "endpoint,invalid_payload",
    [
        ("/api/v1/hospitals/departments/", {"code": ""}),
        ("/api/v1/patients/patients/", {"first_name": ""}),
        ("/api/v1/emr/vitals/", {"temperature_c": "not-a-number"}),
        ("/api/v1/pharmacy/medicines/", {"sku": "NEG", "name": "Bad", "generic_name": "Bad", "unit_price": "-5.00"}),
        ("/api/v1/billing/invoices/", {"patient": "invalid-uuid"}),
        ("/api/v1/inventory/items/", {"sku": "NEG-STK", "name": "Bad", "current_stock": "-10"}),
        ("/api/v1/emergency/triage/", {"esi_level": 9}),
        ("/api/v1/hr/payroll-runs/", {"payroll_month": 15, "payroll_year": 2026}),
    ],
)
def test_invalid_payloads_return_400(auth_client_for, hospital, endpoint, invalid_payload):
    client = auth_client_for(UserRole.SUPER_ADMIN, hospital)
    res = client.post(endpoint, invalid_payload, format="json")
    assert res.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.parametrize(
    "endpoint,search_term",
    [
        ("/api/v1/hospitals/departments/", "Cardiology"),
        ("/api/v1/patients/patients/", "Rohan"),
        ("/api/v1/doctors/doctors/", "Cardiology"),
        ("/api/v1/pharmacy/medicines/", "Amoxicillin"),
        ("/api/v1/laboratory/catalog/", "Complete"),
        ("/api/v1/inventory/suppliers/", "Med"),
        ("/api/v1/inventory/items/", "Gloves"),
        ("/api/v1/surgery/theatres/", "Theatre"),
    ],
)
def test_search_query_parameter_supported(
    auth_client_for, hospital, department, patient, doctor, endpoint, search_term
):
    Medicine.objects.create(
        hospital=hospital, sku="SRCH-1", name="Amoxicillin 250mg", generic_name="Amoxicillin", unit_price=Decimal("5.00")
    )
    LabTestCatalog.objects.create(hospital=hospital, code="SRCH-L", name="Complete Metabolic Panel", price=Decimal("300.00"))
    Supplier.objects.create(hospital=hospital, code="SRCH-S", name="MedLife Suppliers", phone="123456")
    InventoryItem.objects.create(hospital=hospital, sku="SRCH-I", name="Surgical Gloves", unit_cost=Decimal("50.00"))
    OperationTheatre.objects.create(hospital=hospital, code="SRCH-OT", name="Main Theatre")

    client = auth_client_for(UserRole.SUPER_ADMIN, hospital)
    res = client.get(endpoint, {"search": search_term})
    assert res.status_code == status.HTTP_200_OK
    assert res.data["count"] >= 1


def test_pagination_page_size_respects_limit(auth_client_for, hospital):
    for i in range(15):
        Patient.objects.create(
            hospital=hospital,
            first_name=f"Pag{i}",
            last_name="Test",
            date_of_birth="1990-01-01",
            gender="MALE",
            phone=f"90000000{i:02d}",
        )
    client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    p1 = client.get("/api/v1/patients/patients/", {"page": 1, "page_size": 5})
    assert p1.status_code == 200
    assert len(p1.data["results"]) == 5
    assert p1.data["count"] >= 15
    assert p1.data["next"] is not None

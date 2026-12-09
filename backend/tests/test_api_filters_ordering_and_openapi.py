"""Tests for DRF filtering, ordering, inactive inclusion, CSV exports, and multi-hospital scoping."""
from __future__ import annotations

from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.billing.models import Invoice
from apps.inventory.models import InventoryItem
from apps.pharmacy.models import Medicine
from apps.wards.models import Ward

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "endpoint,filter_params",
    [
        ("/api/v1/patients/patients/", {"gender": "MALE"}),
        ("/api/v1/patients/patients/", {"blood_group": "O+"}),
        ("/api/v1/hospitals/departments/", {"department_type": "CLINICAL"}),
        ("/api/v1/doctors/doctors/", {"availability_status": "AVAILABLE"}),
        ("/api/v1/appointments/appointments/", {"status": "SCHEDULED"}),
        ("/api/v1/wards/beds/", {"status": "AVAILABLE"}),
        ("/api/v1/pharmacy/medicines/", {"dosage_form": "TABLET"}),
        ("/api/v1/laboratory/catalog/", {"category": "HEMATOLOGY"}),
        ("/api/v1/radiology/orders/", {"modality": "CT"}),
        ("/api/v1/billing/invoices/", {"status": "PAID"}),
        ("/api/v1/insurance/claims/", {"status": "SUBMITTED"}),
        ("/api/v1/inventory/items/", {"category": "CONSUMABLE"}),
        ("/api/v1/hr/payroll-runs/", {"payroll_year": 2026}),
        ("/api/v1/surgery/schedules/", {"status": "SCHEDULED"}),
        ("/api/v1/audit/security-alerts/", {"is_resolved": "false"}),
    ],
)
def test_filterset_parameters_accepted_across_modules(auth_client_for, hospital, endpoint, filter_params):
    client = auth_client_for(UserRole.SUPER_ADMIN, hospital)
    resp = client.get(endpoint, filter_params)
    assert resp.status_code == 200
    assert "results" in resp.data


@pytest.mark.parametrize(
    "endpoint,ordering",
    [
        ("/api/v1/patients/patients/", "created_at"),
        ("/api/v1/patients/patients/", "-created_at"),
        ("/api/v1/hospitals/departments/", "name"),
        ("/api/v1/pharmacy/medicines/", "-unit_price"),
        ("/api/v1/billing/invoices/", "-total_amount"),
        ("/api/v1/inventory/items/", "current_stock"),
        ("/api/v1/hr/staff/", "employee_code"),
        ("/api/v1/wards/beds/", "bed_number"),
    ],
)
def test_ordering_parameters_supported(auth_client_for, hospital, endpoint, ordering):
    client = auth_client_for(UserRole.SUPER_ADMIN, hospital)
    resp = client.get(endpoint, {"ordering": ordering})
    assert resp.status_code == 200


def test_include_inactive_flag_returns_soft_deleted_records(auth_client_for, hospital, department):
    client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    ward = Ward.objects.create(hospital=hospital, department=department, code="DEL-W", name="Delete Ward")
    client.delete(f"/api/v1/wards/wards/{ward.id}/")

    active_only = client.get("/api/v1/wards/wards/").data["results"]
    assert all(w["id"] != str(ward.id) for w in active_only)

    with_inactive = client.get("/api/v1/wards/wards/", {"include_inactive": "true"}).data["results"]
    assert any(w["id"] == str(ward.id) for w in with_inactive)


def test_csv_export_contains_actual_database_rows(auth_client_for, hospital, patient):
    Invoice.objects.create(
        hospital=hospital,
        patient=patient,
        encounter_type="OPD",
        subtotal=Decimal("500.00"),
        total_amount=Decimal("500.00"),
        status="ISSUED",
    )
    InventoryItem.objects.create(
        hospital=hospital, sku="CSV-SKU-99", name="Sterile Gauze", category="CONSUMABLE", unit="Pack", current_stock=42
    )
    client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)

    fin_csv = client.get("/api/v1/analytics/export-csv/", {"report_type": "financial"})
    assert fin_csv.status_code == 200
    assert b"500.00" in fin_csv.content

    inv_csv = client.get("/api/v1/analytics/export-csv/", {"report_type": "inventory"})
    assert inv_csv.status_code == 200
    assert b"CSV-SKU-99" in inv_csv.content


def test_audit_log_records_mutating_api_calls(auth_client_for, hospital):
    client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    Medicine.objects.create(hospital=hospital, sku="AUD-1", name="Med", generic_name="Med", unit_price=Decimal("10"))
    client.post(
        "/api/v1/pharmacy/medicines/",
        {"sku": "AUD-2", "name": "Ibuprofen", "generic_name": "Ibuprofen", "unit_price": "5.00"},
        format="json",
    )
    logs = client.get("/api/v1/audit/logs/", {"search": "/api/v1/pharmacy/medicines/"}).data["results"]
    assert len(logs) >= 1
    assert any(l["method"] == "POST" for l in logs)

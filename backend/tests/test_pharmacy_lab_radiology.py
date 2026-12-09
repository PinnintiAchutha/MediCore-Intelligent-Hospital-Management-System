"""Tests for Pharmacy (FEFO dispense, stock alerts), Laboratory (PDF report), and Radiology."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.laboratory.models import LabTestCatalog
from apps.pharmacy.models import Medicine, MedicineBatch
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_pharmacy_batch_stock_sync_fefo_dispense_and_alerts(
    auth_client_for, hospital, doctor, doctor_user, patient
):
    pharm_client = auth_client_for(UserRole.PHARMACIST, hospital)
    doc_client = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)

    med = Medicine.objects.create(
        hospital=hospital,
        sku="MED-AMOX-500",
        name="Amoxicillin 500mg",
        generic_name="Amoxicillin",
        category="ANTIBIOTIC",
        dosage_form="CAPSULE",
        strength="500mg",
        unit_price=Decimal("12.50"),
        reorder_level=25,
    )
    # Expired batch must NOT be dispensed
    MedicineBatch.objects.create(
        hospital=hospital,
        medicine=med,
        batch_number="B-EXPIRED",
        quantity_received=50,
        quantity_remaining=50,
        expiry_date=date.today() - timedelta(days=5),
        cost_price=Decimal("8.00"),
    )
    # Soon expiring valid batch (FEFO first)
    b_soon = MedicineBatch.objects.create(
        hospital=hospital,
        medicine=med,
        batch_number="B-SOON",
        quantity_received=15,
        quantity_remaining=15,
        expiry_date=date.today() + timedelta(days=15),
        cost_price=Decimal("8.00"),
    )
    # Later valid batch
    b_later = MedicineBatch.objects.create(
        hospital=hospital,
        medicine=med,
        batch_number="B-LATER",
        quantity_received=20,
        quantity_remaining=20,
        expiry_date=date.today() + timedelta(days=180),
        cost_price=Decimal("8.00"),
    )
    med.refresh_from_db()
    assert med.current_stock == 85

    # Check expiring_soon endpoint
    exp_res = pharm_client.get("/api/v1/pharmacy/medicines/expiring_soon/?days=30")
    assert exp_res.status_code == 200
    assert exp_res.data["count"] >= 1

    rx = doc_client.post(
        "/api/v1/pharmacy/prescriptions/",
        {
            "patient": str(patient.id),
            "doctor": str(doctor.id),
            "notes": "Take after meals",
            "items_input": [
                {
                    "medicine": str(med.id),
                    "dosage": "500mg",
                    "frequency": "TID",
                    "duration_days": 7,
                    "quantity_prescribed": 20,
                }
            ],
        },
        format="json",
    )
    assert rx.status_code == 201
    rx_id = rx.data["id"]

    disp = pharm_client.post(
        f"/api/v1/pharmacy/prescriptions/{rx_id}/dispense/",
        {"counseling_notes": "Complete full 7-day course"},
        format="json",
    )
    assert disp.status_code == 200
    assert disp.data["prescription"]["status"] == "DISPENSED"

    b_soon.refresh_from_db()
    b_later.refresh_from_db()
    assert b_soon.quantity_remaining == 0
    assert b_later.quantity_remaining == 15

    # Low stock endpoint check after stock drops below reorder level if needed
    med.current_stock = 10
    med.save(update_fields=["current_stock"])
    low = pharm_client.get("/api/v1/pharmacy/medicines/low_stock/")
    assert low.status_code == 200
    assert any(m["id"] == str(med.id) for m in low.data["results"])


def test_pharmacy_dispense_fails_when_non_expired_stock_insufficient(
    auth_client_for, hospital, doctor, doctor_user, patient
):
    pharm_client = auth_client_for(UserRole.PHARMACIST, hospital)
    doc_client = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    med = Medicine.objects.create(
        hospital=hospital,
        sku="MED-LOW",
        name="Azithromycin 500mg",
        generic_name="Azithromycin",
        category="ANTIBIOTIC",
        dosage_form="TABLET",
        strength="500mg",
        unit_price=Decimal("20.00"),
    )
    MedicineBatch.objects.create(
        hospital=hospital,
        medicine=med,
        batch_number="B-ONLY-3",
        quantity_received=3,
        quantity_remaining=3,
        expiry_date=date.today() + timedelta(days=90),
        cost_price=Decimal("10.00"),
    )
    rx = doc_client.post(
        "/api/v1/pharmacy/prescriptions/",
        {
            "patient": str(patient.id),
            "doctor": str(doctor.id),
            "items_input": [{"medicine": str(med.id), "dosage": "500mg", "frequency": "OD", "duration_days": 10, "quantity_prescribed": 10}],
        },
        format="json",
    ).data["id"]

    fail = pharm_client.post(f"/api/v1/pharmacy/prescriptions/{rx}/dispense/", {}, format="json")
    assert fail.status_code == 400


def test_laboratory_workflow_and_pdf_report_generation(
    auth_client_for, hospital, doctor_user, patient
):
    lab_client = auth_client_for(UserRole.LAB_TECH, hospital)
    doc_client = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)

    test_cat = LabTestCatalog.objects.create(
        hospital=hospital,
        code="CBC-01",
        name="Complete Blood Count",
        category="HEMATOLOGY",
        sample_type="EDTA Whole Blood",
        normal_range_text="12.0 - 16.0",
        unit="g/dL",
        price=Decimal("450.00"),
    )
    order = doc_client.post(
        "/api/v1/laboratory/orders/",
        {"patient": str(patient.id), "test": str(test_cat.id), "priority": "URGENT"},
        format="json",
    )
    assert order.status_code == 201
    oid = order.data["id"]

    collect = lab_client.post(f"/api/v1/laboratory/orders/{oid}/collect_sample/")
    assert collect.status_code == 200
    assert collect.data["sample_barcode"].startswith("BC-")

    result = lab_client.post(
        f"/api/v1/laboratory/orders/{oid}/submit_result/",
        {"result_value": "11.2", "reference_range": "12.0 - 16.0", "unit": "g/dL", "is_abnormal": True, "interpretation": "Mild anemia"},
        format="json",
    )
    assert result.status_code == 200
    assert result.data["status"] == "COMPLETED"

    verify = lab_client.post(f"/api/v1/laboratory/orders/{oid}/verify/")
    assert verify.status_code == 200
    assert verify.data["status"] == "VERIFIED"

    pdf_res = lab_client.get(f"/api/v1/laboratory/orders/{oid}/download_report/")
    assert pdf_res.status_code == 200
    assert pdf_res["Content-Type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")


def test_radiology_schedule_complete_and_finalize_report(
    auth_client_for, hospital, doctor_user, patient
):
    tech_client = auth_client_for(UserRole.LAB_TECH, hospital)
    doc_client = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)

    order = doc_client.post(
        "/api/v1/radiology/orders/",
        {
            "patient": str(patient.id),
            "modality": "CT",
            "body_part": "Chest",
            "clinical_indication": "Rule out PE",
            "priority": "STAT",
        },
        format="json",
    )
    assert order.status_code == 201
    rid = order.data["id"]

    sched = tech_client.post(
        f"/api/v1/radiology/orders/{rid}/schedule/",
        {"scheduled_at": (timezone.now() + timedelta(hours=2)).isoformat()},
        format="json",
    )
    assert sched.status_code == 200
    assert sched.data["status"] == "SCHEDULED"

    comp = tech_client.post(f"/api/v1/radiology/orders/{rid}/complete_imaging/", {}, format="json")
    assert comp.status_code == 200
    assert comp.data["status"] == "COMPLETED"

    fin = doc_client.post(
        f"/api/v1/radiology/orders/{rid}/finalize_report/",
        {"findings": "No filling defect in pulmonary arteries.", "impression": "Negative for PE", "is_critical": False},
        format="json",
    )
    assert fin.status_code == 200
    assert fin.data["status"] == "REPORTED"

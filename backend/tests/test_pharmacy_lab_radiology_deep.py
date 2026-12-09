"""Deep integration tests for multi-batch FEFO Pharmacy, Lab abnormal flagging, and Radiology."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.laboratory.models import LabResult, LabTestCatalog
from apps.pharmacy.models import Medicine, MedicineBatch, PharmacyDispense
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_pharmacy_multi_batch_fefo_consumption_splits_accurately(
    auth_client_for, hospital, doctor, doctor_user, patient
):
    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    pharm = auth_client_for(UserRole.PHARMACIST, hospital)

    med = Medicine.objects.create(
        hospital=hospital,
        sku="FEFO-MET-500",
        name="Metformin 500mg ER",
        generic_name="Metformin",
        category="ANTIDIABETIC",
        unit_price=Decimal("4.00"),
        reorder_level=10,
    )
    # Expired batch (must be skipped)
    expired = MedicineBatch.objects.create(
        hospital=hospital,
        medicine=med,
        batch_number="EXP-00",
        quantity_received=50,
        quantity_remaining=50,
        expiry_date=date.today() - timedelta(days=2),
        cost_price=Decimal("2.00"),
    )
    # Nearest future batch (10 units)
    batch_first = MedicineBatch.objects.create(
        hospital=hospital,
        medicine=med,
        batch_number="FEFO-01",
        quantity_received=10,
        quantity_remaining=10,
        expiry_date=date.today() + timedelta(days=15),
        cost_price=Decimal("2.00"),
    )
    # Farther future batch (25 units)
    batch_second = MedicineBatch.objects.create(
        hospital=hospital,
        medicine=med,
        batch_number="FEFO-02",
        quantity_received=25,
        quantity_remaining=25,
        expiry_date=date.today() + timedelta(days=120),
        cost_price=Decimal("2.00"),
    )

    rx = doc.post(
        "/api/v1/pharmacy/prescriptions/",
        {
            "patient": str(patient.id),
            "doctor": str(doctor.id),
            "items_input": [
                {"medicine": str(med.id), "dosage": "500mg", "frequency": "BD", "duration_days": 10, "quantity_prescribed": 18}
            ],
        },
        format="json",
    ).data

    disp = pharm.post(f"/api/v1/pharmacy/prescriptions/{rx['id']}/dispense/", {"counseling_notes": "Take with dinner"}, format="json")
    assert disp.status_code == 200

    expired.refresh_from_db()
    batch_first.refresh_from_db()
    batch_second.refresh_from_db()
    assert expired.quantity_remaining == 50  # Never touched
    assert batch_first.quantity_remaining == 0   # 10 drained first
    assert batch_second.quantity_remaining == 17  # 8 drained second
    assert PharmacyDispense.objects.filter(prescription_id=rx["id"]).exists()


def test_laboratory_stat_abnormal_result_and_verification_workflow(
    auth_client_for, hospital, doctor_user, patient
):
    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    lab = auth_client_for(UserRole.LAB_TECH, hospital)

    cat = LabTestCatalog.objects.create(
        hospital=hospital, code="K-SERUM", name="Serum Potassium", category="BIOCHEMISTRY", price=Decimal("320.00")
    )
    ord_res = doc.post(
        "/api/v1/laboratory/orders/",
        {"patient": str(patient.id), "test": str(cat.id), "priority": "STAT", "clinical_notes": "Rule out hyperkalemia"},
        format="json",
    )
    assert ord_res.status_code == 201
    oid = ord_res.data["id"]

    assert lab.post(f"/api/v1/laboratory/orders/{oid}/collect_sample/").status_code == 200
    res_sub = lab.post(
        f"/api/v1/laboratory/orders/{oid}/submit_result/",
        {"result_value": "6.3", "reference_range": "3.5-5.1", "unit": "mmol/L", "is_abnormal": True, "interpretation": "Critical hyperkalemia"},
        format="json",
    )
    assert res_sub.status_code == 200
    assert lab.post(f"/api/v1/laboratory/orders/{oid}/verify/").status_code == 200

    result_obj = LabResult.objects.get(lab_order_id=oid)
    assert result_obj.is_abnormal is True
    assert result_obj.verified_by is not None


def test_radiology_imaging_record_creation_and_report_finalization(
    auth_client_for, hospital, doctor_user, patient
):
    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    tech = auth_client_for(UserRole.LAB_TECH, hospital)

    order = doc.post(
        "/api/v1/radiology/orders/",
        {"patient": str(patient.id), "modality": "CT", "body_part": "Thorax", "priority": "STAT", "clinical_indication": "PE workup"},
        format="json",
    ).data
    oid = order["id"]

    assert tech.post(
        f"/api/v1/radiology/orders/{oid}/schedule/",
        {"scheduled_at": (timezone.now() + timedelta(hours=1)).isoformat()},
        format="json",
    ).status_code == 200
    assert tech.post(
        f"/api/v1/radiology/orders/{oid}/complete_imaging/",
        {"study_uid": "DICOM-1.2.840.999", "pacs_url": "https://pacs.local/study/999", "findings": "No filling defects"},
        format="json",
    ).status_code == 200
    rep = doc.post(
        f"/api/v1/radiology/orders/{oid}/finalize_report/",
        {"impression": "Negative for pulmonary embolism"},
        format="json",
    )
    assert rep.status_code == 200
    assert rep.data["status"] == "REPORTED"

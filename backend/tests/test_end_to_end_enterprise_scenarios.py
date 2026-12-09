"""Comprehensive enterprise end-to-end integration journeys across all MediCore domains."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.analytics.management.commands.verify_data_integrity import collect_integrity_report
from apps.emr.models import Allergy
from apps.laboratory.models import LabTestCatalog
from apps.pharmacy.models import Medicine, MedicineBatch
from apps.surgery.models import OperationTheatre
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_enterprise_acute_cardiac_care_end_to_end_journey(
    auth_client_for, hospital, department, doctor, doctor_user, patient, ward_and_bed
):
    ward, bed = ward_and_bed
    recep = auth_client_for(UserRole.RECEPTIONIST, hospital)
    nurse = auth_client_for(UserRole.NURSE, hospital)
    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    lab = auth_client_for(UserRole.LAB_TECH, hospital)
    pharm = auth_client_for(UserRole.PHARMACIST, hospital)
    acc = auth_client_for(UserRole.ACCOUNTANT, hospital)

    # 1. Record drug allergy and run clinical safety check prior to prescribing
    Allergy.objects.create(hospital=hospital, patient=patient, allergen="Penicillin", severity="SEVERE", reaction="Bronchospasm")
    safety = doc.post(
        "/api/v1/emr/clinical-safety-check/",
        {"patient": str(patient.id), "medications": ["Amoxicillin 500mg", "Aspirin 81mg"]},
        format="json",
    )
    assert safety.status_code == 200
    assert safety.data["has_safety_warnings"] is True

    # 2. ER Arrival + ESI-1 Triage
    er = nurse.post(
        "/api/v1/emergency/visits/",
        {"patient": str(patient.id), "arrival_mode": "AMBULANCE", "chief_complaint": "STEMI", "assigned_doctor": str(doctor.id)},
        format="json",
    ).data
    assert nurse.post(
        "/api/v1/emergency/triage/",
        {"emergency_visit": er["id"], "esi_level": 1, "pain_score": 9, "vital_snapshot_json": {"bp": "88/54", "hr": 124}, "red_flags": "ST Elevation"},
        format="json",
    ).status_code == 201

    # 3. Allocate ICU Bed & Admit IPD
    assert nurse.post(f"/api/v1/wards/beds/{bed.id}/allocate/", {"patient": str(patient.id)}, format="json").status_code in (200, 201)
    adm = doc.post(
        "/api/v1/ipd/admissions/",
        {
            "patient": str(patient.id),
            "attending_doctor": str(doctor.id),
            "department": str(department.id),
            "ward": str(ward.id),
            "bed": str(bed.id),
            "admission_type": "EMERGENCY",
            "admission_reason": "Acute STEMI - CCU Admission",
        },
        format="json",
    ).data

    # 4. Nursing Care Plan + IV MAR Administration
    assert nurse.post(
        "/api/v1/nursing/care-plans/",
        {"patient": str(patient.id), "admission": adm["id"], "care_diagnosis": "Decreased cardiac output", "goals": "MAP >= 65", "interventions": "Continuous telemetry"},
        format="json",
    ).status_code == 201
    mar = nurse.post(
        "/api/v1/nursing/medications/",
        {"patient": str(patient.id), "admission": adm["id"], "medicine_name": "Heparin 5000U IV", "dose": "5000U", "route": "IV", "scheduled_time": timezone.now().isoformat()},
        format="json",
    ).data
    assert nurse.post(f"/api/v1/nursing/medications/{mar['id']}/administer/").status_code == 200

    # 5. STAT Troponin Lab + PDF Report
    cat = LabTestCatalog.objects.create(hospital=hospital, code="TROP-HS", name="High-Sensitivity Troponin", price=Decimal("1200.00"))
    lab_ord = doc.post("/api/v1/laboratory/orders/", {"patient": str(patient.id), "test": str(cat.id), "priority": "STAT"}, format="json").data
    assert lab.post(f"/api/v1/laboratory/orders/{lab_ord['id']}/collect_sample/").status_code == 200
    assert lab.post(f"/api/v1/laboratory/orders/{lab_ord['id']}/submit_result/", {"result_value": "480", "reference_range": "<14", "unit": "ng/L", "is_abnormal": True}, format="json").status_code == 200
    assert lab.post(f"/api/v1/laboratory/orders/{lab_ord['id']}/verify/").status_code == 200
    assert lab.get(f"/api/v1/laboratory/orders/{lab_ord['id']}/download_report/").content.startswith(b"%PDF-")

    # 6. Cath Lab / OT Emergency Procedure
    ot = OperationTheatre.objects.create(hospital=hospital, code="CATH-1", name="Cardiac Cath Lab 1", theatre_type="CARDIAC")
    surg = doc.post(
        "/api/v1/surgery/schedules/",
        {
            "patient": str(patient.id),
            "lead_surgeon": str(doctor.id),
            "anesthesiologist_name": "Dr. Kavita Rao",
            "operation_theatre": str(ot.id),
            "procedure_name": "Primary PCI LAD Stent",
            "scheduled_start": (timezone.now() + timedelta(hours=1)).isoformat(),
            "scheduled_end": (timezone.now() + timedelta(hours=3)).isoformat(),
        },
        format="json",
    ).data
    assert doc.post(f"/api/v1/surgery/schedules/{surg['id']}/complete_pre_op/", {}, format="json").status_code == 200
    assert doc.post(f"/api/v1/surgery/schedules/{surg['id']}/start_surgery/").status_code == 200
    assert doc.post(f"/api/v1/surgery/schedules/{surg['id']}/complete_surgery/", {"post_op_notes": "TIMI 3 flow restored"}, format="json").status_code == 200

    # 7. Discharge Pharmacy Prescribe & Dispense Safe Antiplatelet
    med = Medicine.objects.create(hospital=hospital, sku="CLOP-75", name="Clopidogrel 75mg", generic_name="Clopidogrel", unit_price=Decimal("18.00"))
    MedicineBatch.objects.create(hospital=hospital, medicine=med, batch_number="CL-99", quantity_received=100, quantity_remaining=100, expiry_date=date.today() + timedelta(days=200), cost_price=Decimal("9.00"))
    rx = doc.post(
        "/api/v1/pharmacy/prescriptions/",
        {"patient": str(patient.id), "doctor": str(doctor.id), "items_input": [{"medicine": str(med.id), "dosage": "75mg", "frequency": "OD", "duration_days": 30, "quantity_prescribed": 30}]},
        format="json",
    ).data
    assert pharm.post(f"/api/v1/pharmacy/prescriptions/{rx['id']}/dispense/", {}, format="json").status_code == 200

    # 8. Finalize Discharge Summary & Mark Bed Clean
    ds = doc.post(
        "/api/v1/ipd/discharge-summaries/",
        {"admission": adm["id"], "patient": str(patient.id), "discharge_disposition": "HOME", "final_diagnosis": "Anterior STEMI s/p Primary PCI", "hospital_course": "Stable recovery"},
        format="json",
    ).data
    assert doc.post(f"/api/v1/ipd/discharge-summaries/{ds['id']}/finalize/").status_code == 200
    assert nurse.post(f"/api/v1/wards/beds/{bed.id}/mark_clean/").status_code == 200

    # 9. Billing & Insurance Partial Coverage + Co-Pay Settlement
    prov = acc.post("/api/v1/insurance/providers/", {"code": "CARD-INS", "name": "National Health", "payer_type": "GOVERNMENT"}, format="json").data
    pol = acc.post("/api/v1/insurance/policies/", {"patient": str(patient.id), "provider": prov["id"], "policy_number": "GOV-7788", "coverage_limit": "300000.00", "valid_from": date.today().isoformat(), "valid_to": (date.today() + timedelta(days=365)).isoformat()}, format="json").data
    inv = acc.post(
        "/api/v1/billing/invoices/",
        {"patient": str(patient.id), "encounter_type": "IPD", "items": [{"service_type": "SURGERY", "description": "Primary PCI Package", "quantity": 1, "unit_price": "45000.00"}]},
        format="json",
    ).data
    assert acc.post(f"/api/v1/billing/invoices/{inv['id']}/issue/").status_code == 200
    assert acc.post(f"/api/v1/billing/invoices/{inv['id']}/record_payment/", {"amount": "45000.00", "payment_method": "INSURANCE"}, format="json").status_code == 201
    clm = acc.post("/api/v1/insurance/claims/", {"policy": pol["id"], "invoice": inv["id"], "claimed_amount": "45000.00"}, format="json").data
    assert acc.post(f"/api/v1/insurance/claims/{clm['id']}/submit/").status_code == 200
    assert acc.post(f"/api/v1/insurance/claims/{clm['id']}/adjudicate/", {"decision": "SETTLED", "approved_amount": "45000.00"}, format="json").status_code == 200

    # 10. Executive Telemetry, Compliance Readiness, & Data Integrity all remain HEALTHY
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    assert admin.get("/api/v1/analytics/executive-summary/").data["bed_metrics"]["discharged_count"] == 1
    assert admin.get("/api/v1/analytics/compliance-readiness/").data["controls_total"] == 6
    assert collect_integrity_report()["total_critical_anomalies"] == 0

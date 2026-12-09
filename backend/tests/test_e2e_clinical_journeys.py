"""End-to-end multi-module clinical, ancillary, revenue, and supply-chain journey tests."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.laboratory.models import LabTestCatalog
from apps.pharmacy.models import Medicine, MedicineBatch
from apps.surgery.models import OperationTheatre
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_full_outpatient_clinical_and_revenue_journey(
    auth_client_for, hospital, department, doctor, doctor_user, patient, patient_user
):
    recep = auth_client_for(UserRole.RECEPTIONIST, hospital)
    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    lab = auth_client_for(UserRole.LAB_TECH, hospital)
    pharm = auth_client_for(UserRole.PHARMACIST, hospital)
    acc = auth_client_for(UserRole.ACCOUNTANT, hospital)
    pt_client = auth_client_for(UserRole.PATIENT, hospital, user=patient_user)

    # 1. Book appointment & check in
    appt = recep.post(
        "/api/v1/appointments/appointments/",
        {
            "patient": str(patient.id),
            "doctor": str(doctor.id),
            "department": str(department.id),
            "scheduled_date": date.today().isoformat(),
            "scheduled_time": "09:30:00",
            "visit_type": "CONSULTATION",
            "reason": "Chest discomfort",
        },
        format="json",
    ).data
    assert recep.post(f"/api/v1/appointments/appointments/{appt['id']}/check_in/").status_code == 200

    # 2. Start & complete OPD consultation
    opd = doc.post(
        "/api/v1/opd/visits/",
        {
            "patient": str(patient.id),
            "doctor": str(doctor.id),
            "department": str(department.id),
            "appointment": appt["id"],
            "chief_complaint": "Exertional chest tightness",
        },
        format="json",
    ).data
    assert doc.post(f"/api/v1/opd/visits/{opd['id']}/start_consultation/").status_code == 200

    # 3. Record vitals, diagnosis, signed SOAP note
    vital = doc.post(
        "/api/v1/emr/vitals/",
        {"patient": str(patient.id), "temperature_c": "37.0", "heart_rate_bpm": 88, "systolic_bp": 135, "diastolic_bp": 85, "spo2_pct": 98},
        format="json",
    )
    assert vital.status_code == 201
    assert doc.post(
        "/api/v1/emr/diagnoses/",
        {"patient": str(patient.id), "icd10_code": "R07.9", "description": "Chest pain, unspecified"},
        format="json",
    ).status_code == 201
    note = doc.post(
        "/api/v1/emr/clinical-notes/",
        {"patient": str(patient.id), "note_type": "SOAP", "assessment": "Rule out ischemia", "plan": "Troponin + Atorvastatin"},
        format="json",
    ).data
    assert doc.post(f"/api/v1/emr/clinical-notes/{note['id']}/sign/").status_code == 200

    # 4. Lab order -> sample -> result -> verify -> PDF report
    cat = LabTestCatalog.objects.create(hospital=hospital, code="LIPID", name="Lipid Profile", price=Decimal("600.00"))
    lab_ord = doc.post("/api/v1/laboratory/orders/", {"patient": str(patient.id), "test": str(cat.id), "priority": "URGENT"}, format="json").data
    assert lab.post(f"/api/v1/laboratory/orders/{lab_ord['id']}/collect_sample/").status_code == 200
    assert lab.post(f"/api/v1/laboratory/orders/{lab_ord['id']}/submit_result/", {"result_value": "195", "reference_range": "<200", "unit": "mg/dL"}, format="json").status_code == 200
    assert lab.post(f"/api/v1/laboratory/orders/{lab_ord['id']}/verify/").status_code == 200
    assert lab.get(f"/api/v1/laboratory/orders/{lab_ord['id']}/download_report/").content.startswith(b"%PDF-")

    # 5. Prescription -> FEFO Dispense
    med = Medicine.objects.create(hospital=hospital, sku="ATOR-20", name="Atorvastatin 20mg", generic_name="Atorvastatin", unit_price=Decimal("15.00"))
    MedicineBatch.objects.create(hospital=hospital, medicine=med, batch_number="AT-01", quantity_received=100, quantity_remaining=100, expiry_date=date.today() + timedelta(days=120), cost_price=Decimal("8.00"))
    rx = doc.post(
        "/api/v1/pharmacy/prescriptions/",
        {"patient": str(patient.id), "doctor": str(doctor.id), "opd_visit": opd["id"], "items_input": [{"medicine": str(med.id), "dosage": "20mg", "frequency": "HS", "duration_days": 30, "quantity_prescribed": 30}]},
        format="json",
    ).data
    assert pharm.post(f"/api/v1/pharmacy/prescriptions/{rx['id']}/dispense/", {}, format="json").status_code == 200

    assert doc.post(f"/api/v1/opd/visits/{opd['id']}/complete_consultation/", {"treatment_plan": "Follow up 2 weeks"}, format="json").status_code == 200
    assert recep.post(f"/api/v1/appointments/appointments/{appt['id']}/complete/").status_code == 200

    # 6. Billing Invoice -> Insurance Claim -> Payment
    inv = acc.post(
        "/api/v1/billing/invoices/",
        {
            "patient": str(patient.id),
            "encounter_type": "OPD",
            "items": [
                {"service_type": "CONSULTATION", "description": "OPD Consult", "quantity": 1, "unit_price": "800.00"},
                {"service_type": "LAB", "description": "Lipid Profile", "quantity": 1, "unit_price": "600.00"},
                {"service_type": "PHARMACY", "description": "Atorvastatin x30", "quantity": 30, "unit_price": "15.00"},
            ],
        },
        format="json",
    ).data
    assert acc.post(f"/api/v1/billing/invoices/{inv['id']}/issue/").status_code == 200
    pay = acc.post(f"/api/v1/billing/invoices/{inv['id']}/record_payment/", {"amount": inv["total_amount"], "payment_method": "CARD"}, format="json")
    assert pay.status_code == 201
    assert pay.data["invoice"]["status"] == "PAID"

    # 7. Patient Portal reflects complete clinical journey
    portal = pt_client.get("/api/v1/patients/patients/portal_summary/").data
    assert len(portal["recent_vitals"]) >= 1
    assert len(portal["lab_orders"]) >= 1
    assert portal["unpaid_invoices_count"] == 0


def test_full_emergency_to_ipd_surgery_discharge_journey(
    auth_client_for, hospital, department, doctor, doctor_user, patient, ward_and_bed
):
    ward, bed = ward_and_bed
    nurse = auth_client_for(UserRole.NURSE, hospital)
    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)

    # 1. ER Visit + ESI-1 Triage
    er = nurse.post(
        "/api/v1/emergency/visits/",
        {"patient": str(patient.id), "arrival_mode": "AMBULANCE", "chief_complaint": "Acute appendicitis", "assigned_doctor": str(doctor.id)},
        format="json",
    ).data
    assert nurse.post(
        "/api/v1/emergency/triage/",
        {"emergency_visit": er["id"], "esi_level": 2, "pain_score": 8, "vital_snapshot_json": {"bp": "110/70"}},
        format="json",
    ).status_code == 201

    # 2. Allocate Bed -> Admit IPD
    assert nurse.post(f"/api/v1/wards/beds/{bed.id}/allocate/", {"patient": str(patient.id)}, format="json").status_code in (200, 201)
    adm = doc.post(
        "/api/v1/ipd/admissions/",
        {"patient": str(patient.id), "attending_doctor": str(doctor.id), "department": str(department.id), "ward": str(ward.id), "bed": str(bed.id), "admission_type": "EMERGENCY", "admission_reason": "Appendicitis for surgery"},
        format="json",
    ).data

    # 3. Nursing Care Plan & MAR
    assert nurse.post("/api/v1/nursing/care-plans/", {"patient": str(patient.id), "admission": adm["id"], "care_diagnosis": "Acute abdominal pain", "goals": "Pain control", "interventions": "NPO + IV fluids"}, format="json").status_code == 201
    mar = nurse.post("/api/v1/nursing/medications/", {"patient": str(patient.id), "admission": adm["id"], "medicine_name": "Ceftriaxone 1g", "dose": "1g", "route": "IV", "scheduled_time": timezone.now().isoformat()}, format="json").data
    assert nurse.post(f"/api/v1/nursing/medications/{mar['id']}/administer/").status_code == 200

    # 4. OT Surgery Lifecycle
    ot = OperationTheatre.objects.create(hospital=hospital, code="OT-EM", name="Emergency OT", theatre_type="GENERAL")
    surg = doc.post(
        "/api/v1/surgery/schedules/",
        {"patient": str(patient.id), "lead_surgeon": str(doctor.id), "anesthesiologist_name": "Dr. Nair", "operation_theatre": str(ot.id), "procedure_name": "Laparoscopic Appendectomy", "scheduled_start": (timezone.now() + timedelta(hours=1)).isoformat(), "scheduled_end": (timezone.now() + timedelta(hours=3)).isoformat()},
        format="json",
    ).data
    assert doc.post(f"/api/v1/surgery/schedules/{surg['id']}/complete_pre_op/", {}, format="json").status_code == 200
    assert doc.post(f"/api/v1/surgery/schedules/{surg['id']}/start_surgery/").status_code == 200
    assert doc.post(f"/api/v1/surgery/schedules/{surg['id']}/complete_surgery/", {"post_op_notes": "Clean appendectomy"}, format="json").status_code == 200

    # 5. IPD Round Note -> Discharge Finalize -> Bed Cleaning -> Clean
    assert doc.post("/api/v1/ipd/round-notes/", {"admission": adm["id"], "doctor": str(doctor.id), "clinical_status": "STABLE", "observations": "Tolerating oral fluids"}, format="json").status_code == 201
    ds = doc.post(
        "/api/v1/ipd/discharge-summaries/",
        {"admission": adm["id"], "patient": str(patient.id), "discharge_disposition": "HOME", "final_diagnosis": "Acute appendicitis s/p appendectomy", "hospital_course": "Uneventful recovery"},
        format="json",
    ).data
    assert doc.post(f"/api/v1/ipd/discharge-summaries/{ds['id']}/finalize/").status_code == 200
    bed.refresh_from_db()
    assert bed.status == "CLEANING"
    assert nurse.post(f"/api/v1/wards/beds/{bed.id}/mark_clean/").status_code == 200
    bed.refresh_from_db()
    assert bed.status == "AVAILABLE"

"""Tests for ReportLab PDF generators, Pharmacy drug-allergy safety checks, and Security posture."""
from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.emr.models import Allergy
from apps.hr.models import PayrollRun, Payslip, StaffProfile
from apps.ipd.models import DischargeSummary, IPDAdmission
from apps.pharmacy.models import Medicine, Prescription, PrescriptionItem

pytestmark = pytest.mark.django_db


def test_billing_invoice_pdf_receipt_endpoint(auth_client_for, hospital, patient):
    acc = auth_client_for(UserRole.ACCOUNTANT, hospital)
    inv = acc.post(
        "/api/v1/billing/invoices/",
        {
            "patient": str(patient.id),
            "encounter_type": "OPD",
            "items": [{"service_type": "CONSULT", "description": "OPD Consult", "quantity": 1, "unit_price": "500.00"}],
        },
        format="json",
    ).data
    pdf = acc.get(f"/api/v1/billing/invoices/{inv['id']}/download_receipt/")
    assert pdf.status_code == 200
    assert pdf["Content-Type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF-")


def test_ipd_discharge_summary_pdf_endpoint(auth_client_for, hospital, department, doctor, doctor_user, patient):
    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    adm = IPDAdmission.objects.create(
        hospital=hospital, patient=patient, attending_doctor=doctor, department=department, admission_reason="Monitoring"
    )
    ds = DischargeSummary.objects.create(
        hospital=hospital,
        admission=adm,
        patient=patient,
        prepared_by=doctor_user,
        final_diagnosis="Resolved syncope",
        hospital_course="24h telemetry normal",
    )
    pdf = doc.get(f"/api/v1/ipd/discharge-summaries/{ds.id}/download_summary/")
    assert pdf.status_code == 200
    assert pdf["Content-Type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF-")


def test_pharmacy_safety_check_detects_allergy_and_duplicate_therapy(
    auth_client_for, hospital, doctor, doctor_user, patient
):
    Allergy.objects.create(
        hospital=hospital,
        patient=patient,
        allergen="Penicillin",
        reaction="Anaphylaxis",
        severity="LIFE_THREATENING",
        status="ACTIVE",
    )
    med = Medicine.objects.create(
        hospital=hospital,
        sku="PEN-V",
        name="Penicillin V 500mg",
        generic_name="Penicillin",
        unit_price=Decimal("10.00"),
        interaction_warnings="Avoid with Methotrexate",
    )
    rx = Prescription.objects.create(hospital=hospital, patient=patient, doctor=doctor)
    PrescriptionItem.objects.create(
        hospital=hospital, prescription=rx, medicine=med, dosage="500mg", frequency="BID", duration_days=5, quantity_prescribed=10
    )
    PrescriptionItem.objects.create(
        hospital=hospital, prescription=rx, medicine=med, dosage="500mg", frequency="OD", duration_days=5, quantity_prescribed=5
    )

    pharm = auth_client_for(UserRole.PHARMACIST, hospital)
    res = pharm.get(f"/api/v1/pharmacy/prescriptions/{rx.id}/safety_check/")
    assert res.status_code == 200
    assert res.data["risk_level"] == "CRITICAL"
    assert res.data["safe_to_dispense_without_override"] is False
    assert len(res.data["allergy_conflicts"]) == 2
    assert len(res.data["duplicate_therapies"]) == 1


def test_hr_payslip_pdf_download_endpoint(auth_client_for, hospital, department, user_factory):
    hr = auth_client_for(UserRole.HR_MANAGER, hospital)
    u = user_factory(role=UserRole.NURSE, hosp=hospital)
    sp = StaffProfile.objects.create(
        hospital=hospital, user=u, department=department, employee_code="PDF-EMP-1", designation="RN", join_date=date.today(), base_salary=Decimal("35000")
    )
    pr = PayrollRun.objects.create(hospital=hospital, payroll_month=12, payroll_year=2026)
    slip = Payslip.objects.create(
        hospital=hospital,
        payroll_run=pr,
        staff=sp,
        basic_salary=Decimal("35000.00"),
        allowances=Decimal("5000.00"),
        overtime_pay=Decimal("1200.00"),
        deductions=Decimal("500.00"),
        tax=Decimal("4000.00"),
        net_salary=Decimal("36700.00"),
    )
    pdf = hr.get(f"/api/v1/hr/payslips/{slip.id}/download_payslip/")
    assert pdf.status_code == 200
    assert pdf["Content-Type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF-")


def test_security_posture_scorecard_endpoint(auth_client_for, hospital):
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    res = admin.get("/api/v1/audit/security-alerts/posture/")
    assert res.status_code == 200
    assert 0 <= res.data["score"] <= 100
    assert res.data["grade"] in {"A", "B", "C", "D"}

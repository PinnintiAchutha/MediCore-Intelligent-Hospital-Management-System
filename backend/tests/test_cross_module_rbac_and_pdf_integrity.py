"""Deep cross-module permission matrix, PDF generation, and audit logging verification."""
from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.audit.models import AuditLog
from apps.billing.models import Invoice, InvoiceLineItem, Payment
from apps.hr.models import PayrollRun, Payslip, StaffProfile
from apps.ipd.models import DischargeSummary, IPDAdmission
from apps.laboratory.models import LabOrder, LabResult, LabTestCatalog
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_all_four_pdf_downloads_return_valid_pdf_bytes(
    auth_client_for, hospital, department, doctor, doctor_user, patient, ward_and_bed, user_factory
):
    admin = auth_client_for(UserRole.SUPER_ADMIN, hospital)
    ward, bed = ward_and_bed

    # 1. Lab Report PDF
    cat = LabTestCatalog.objects.create(hospital=hospital, code="PDF-CMP", name="Comprehensive Metabolic", price=Decimal("850"))
    lab_ord = LabOrder.objects.create(hospital=hospital, patient=patient, ordered_by=doctor_user, test=cat, status="VERIFIED")
    LabResult.objects.create(hospital=hospital, lab_order=lab_ord, result_value="140", unit="mmol/L", reference_range="135-145")
    lab_pdf = admin.get(f"/api/v1/laboratory/orders/{lab_ord.id}/download_report/")
    assert lab_pdf.status_code == 200
    assert lab_pdf.content.startswith(b"%PDF-")

    # 2. Discharge Summary PDF
    adm = IPDAdmission.objects.create(
        hospital=hospital,
        patient=patient,
        attending_doctor=doctor,
        department=department,
        ward=ward,
        bed=bed,
        admission_type="ELECTIVE",
        admission_reason="PDF Discharge Verification",
        status="DISCHARGED",
        actual_discharge_at=timezone.now(),
    )
    ds = DischargeSummary.objects.create(
        hospital=hospital,
        admission=adm,
        patient=patient,
        prepared_by=doctor_user,
        discharge_disposition="HOME",
        final_diagnosis="Stable Hypertensive Urgency",
        hospital_course="Responded well to oral therapy",
        is_finalized=True,
    )
    ds_pdf = admin.get(f"/api/v1/ipd/discharge-summaries/{ds.id}/download_summary/")
    assert ds_pdf.status_code == 200
    assert ds_pdf.content.startswith(b"%PDF-")

    # 3. Billing Receipt PDF
    inv = Invoice.objects.create(hospital=hospital, patient=patient, status="ISSUED")
    InvoiceLineItem.objects.create(invoice=inv, service_type="WARD", description="General Ward Stay", quantity=Decimal("1"), unit_price=Decimal("3000"))
    Payment.objects.create(hospital=hospital, invoice=inv, amount=Decimal("3000"), payment_method="CARD")
    rec_pdf = admin.get(f"/api/v1/billing/invoices/{inv.id}/download_receipt/")
    assert rec_pdf.status_code == 200
    assert rec_pdf.content.startswith(b"%PDF-")

    # 4. HR Payslip PDF
    staff_u = user_factory(role=UserRole.DOCTOR, hosp=hospital)
    staff = StaffProfile.objects.create(
        hospital=hospital, user=staff_u, department=department, employee_code="PDF-EMP-1", designation="Resident", join_date=date(2024, 2, 1), base_salary=Decimal("60000")
    )
    run = PayrollRun.objects.create(hospital=hospital, payroll_month=12, payroll_year=2026, status="PAID")
    slip = Payslip.objects.create(
        hospital=hospital,
        payroll_run=run,
        staff=staff,
        basic_salary=Decimal("60000"),
        allowances=Decimal("5000"),
        deductions=Decimal("2000"),
        net_salary=Decimal("63000"),
    )
    slip_pdf = admin.get(f"/api/v1/hr/payslips/{slip.id}/download_payslip/")
    assert slip_pdf.status_code == 200
    assert slip_pdf.content.startswith(b"%PDF-")


def test_mutating_api_calls_create_audit_trail_entries(auth_client_for, hospital):
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    before_count = AuditLog.objects.count()
    res = admin.post(
        "/api/v1/patients/patients/",
        {
            "first_name": "Audit",
            "last_name": "Patient",
            "date_of_birth": "1991-06-15",
            "gender": "FEMALE",
            "blood_group": "AB+",
            "phone": "+91-9123456789",
        },
        format="json",
    )
    assert res.status_code == 201
    assert AuditLog.objects.count() > before_count


@pytest.mark.parametrize(
    "role,allowed_url,forbidden_url",
    [
        (UserRole.PHARMACIST, "/api/v1/pharmacy/medicines/", "/api/v1/hr/payroll-runs/"),
        (UserRole.LAB_TECH, "/api/v1/laboratory/orders/", "/api/v1/billing/invoices/"),
        (UserRole.ACCOUNTANT, "/api/v1/billing/invoices/", "/api/v1/surgery/schedules/"),
        (UserRole.HR_MANAGER, "/api/v1/hr/staff/", "/api/v1/emr/clinical-notes/"),
        (UserRole.RECEPTIONIST, "/api/v1/appointments/appointments/", "/api/v1/pharmacy/dispenses/"),
    ],
)
def test_least_privilege_role_segregation_across_modules(auth_client_for, hospital, role, allowed_url, forbidden_url):
    client = auth_client_for(role, hospital)
    ok = client.get(allowed_url)
    assert ok.status_code == 200
    denied = client.get(forbidden_url)
    assert denied.status_code == 403

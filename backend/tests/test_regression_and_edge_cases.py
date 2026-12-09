"""Regression, negative state-transition, cross-hospital isolation, and edge-case tests."""
from __future__ import annotations

import uuid
from datetime import date, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.billing.models import Invoice
from apps.insurance.models import InsuranceClaim, InsurancePolicy, InsuranceProvider
from apps.inventory.models import InventoryItem, PurchaseOrder, PurchaseOrderItem, Supplier
from apps.laboratory.models import LabOrder, LabTestCatalog
from apps.pharmacy.models import Prescription
from apps.surgery.models import OperationTheatre, SurgerySchedule
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_cannot_verify_uncompleted_lab_order(auth_client_for, hospital, patient, doctor_user):
    cat = LabTestCatalog.objects.create(hospital=hospital, code="TSH-1", name="TSH", price=Decimal("400.00"))
    order = LabOrder.objects.create(hospital=hospital, patient=patient, ordered_by=doctor_user, test=cat)
    lab_client = auth_client_for(UserRole.LAB_TECH, hospital)
    res = lab_client.post(f"/api/v1/laboratory/orders/{order.id}/verify/")
    assert res.status_code == 400


def test_cannot_download_lab_report_before_result_exists(auth_client_for, hospital, patient, doctor_user):
    cat = LabTestCatalog.objects.create(hospital=hospital, code="CRP-1", name="CRP", price=Decimal("350.00"))
    order = LabOrder.objects.create(hospital=hospital, patient=patient, ordered_by=doctor_user, test=cat)
    lab_client = auth_client_for(UserRole.LAB_TECH, hospital)
    res = lab_client.get(f"/api/v1/laboratory/orders/{order.id}/download_report/")
    assert res.status_code == 400


def test_cannot_dispense_cancelled_prescription(auth_client_for, hospital, patient, doctor):
    rx = Prescription.objects.create(hospital=hospital, patient=patient, doctor=doctor, status="CANCELLED")
    pharm_client = auth_client_for(UserRole.PHARMACIST, hospital)
    res = pharm_client.post(f"/api/v1/pharmacy/prescriptions/{rx.id}/dispense/", {}, format="json")
    assert res.status_code == 400


def test_cannot_pay_cancelled_invoice(auth_client_for, hospital, patient):
    inv = Invoice.objects.create(
        hospital=hospital, patient=patient, total_amount=Decimal("500.00"), status="CANCELLED"
    )
    acc_client = auth_client_for(UserRole.ACCOUNTANT, hospital)
    res = acc_client.post(
        f"/api/v1/billing/invoices/{inv.id}/record_payment/",
        {"amount": "100.00", "payment_method": "CASH"},
        format="json",
    )
    assert res.status_code == 400


def test_cannot_adjudicate_draft_insurance_claim(auth_client_for, hospital, patient):
    prov = InsuranceProvider.objects.create(hospital=hospital, code="P1", name="P1")
    pol = InsurancePolicy.objects.create(
        hospital=hospital,
        patient=patient,
        provider=prov,
        policy_number="POL-1",
        coverage_limit=Decimal("100000"),
        valid_from=date.today(),
        valid_to=date.today() + timedelta(days=30),
    )
    inv = Invoice.objects.create(hospital=hospital, patient=patient, total_amount=Decimal("1000"))
    claim = InsuranceClaim.objects.create(
        hospital=hospital, policy=pol, invoice=inv, claimed_amount=Decimal("1000"), status="DRAFT"
    )
    acc_client = auth_client_for(UserRole.ACCOUNTANT, hospital)
    res = acc_client.post(
        f"/api/v1/insurance/claims/{claim.id}/adjudicate/",
        {"decision": "APPROVED"},
        format="json",
    )
    assert res.status_code == 400


def test_cannot_receive_unapproved_purchase_order(auth_client_for, hospital, doctor_user):
    sup = Supplier.objects.create(hospital=hospital, code="S-R", name="Supplier", phone="123")
    item = InventoryItem.objects.create(hospital=hospital, sku="IT-R", name="Mask", unit_cost=Decimal("10"))
    po = PurchaseOrder.objects.create(hospital=hospital, supplier=sup, created_by=doctor_user, status="DRAFT")
    PurchaseOrderItem.objects.create(hospital=hospital, purchase_order=po, item=item, quantity_ordered=10, unit_cost=Decimal("10"))
    admin_client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    res = admin_client.post(f"/api/v1/inventory/purchase-orders/{po.id}/receive_goods/", {}, format="json")
    assert res.status_code == 400


def test_cannot_start_surgery_in_maintenance_theatre(auth_client_for, hospital, patient, doctor, doctor_user):
    ot = OperationTheatre.objects.create(hospital=hospital, code="OT-M", name="Maint OT", status="MAINTENANCE")
    sched = SurgerySchedule.objects.create(
        hospital=hospital,
        patient=patient,
        lead_surgeon=doctor,
        operation_theatre=ot,
        procedure_name="Appendectomy",
        scheduled_start=timezone.now() + timedelta(hours=1),
        scheduled_end=timezone.now() + timedelta(hours=3),
    )
    doc_client = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    res = doc_client.post(f"/api/v1/surgery/schedules/{sched.id}/start_surgery/")
    assert res.status_code == 400


def test_cross_hospital_object_access_blocked_for_non_super_admin(
    auth_client_for, hospital, second_hospital, second_department
):
    h1_admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    res = h1_admin.get(f"/api/v1/hospitals/departments/{second_department.id}/")
    assert res.status_code == 404


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/v1/patients/patients/",
        "/api/v1/appointments/appointments/",
        "/api/v1/pharmacy/medicines/",
        "/api/v1/billing/invoices/",
        "/api/v1/hr/staff/",
        "/api/v1/surgery/theatres/",
    ],
)
def test_nonexistent_uuid_returns_404(auth_client_for, hospital, endpoint):
    client = auth_client_for(UserRole.SUPER_ADMIN, hospital)
    res = client.get(f"{endpoint}{uuid.uuid4()}/")
    assert res.status_code == 404

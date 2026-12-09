"""Tests for Billing, Payments, Insurance Claims, Inventory/Procurement, and HR/Payroll."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.hr.models import StaffProfile
from apps.inventory.models import InventoryItem, StockTransaction, Supplier

pytestmark = pytest.mark.django_db


def test_invoice_line_items_partial_and_full_payment_and_summary(auth_client_for, hospital, patient):
    acc_client = auth_client_for(UserRole.ACCOUNTANT, hospital)

    inv = acc_client.post(
        "/api/v1/billing/invoices/",
        {
            "patient": str(patient.id),
            "encounter_type": "OPD",
            "discount_amount": "100.00",
            "tax_amount": "50.00",
            "due_date": (date.today() + timedelta(days=7)).isoformat(),
            "items": [
                {"service_type": "CONSULTATION", "description": "Cardiology Consult", "quantity": 1, "unit_price": "1000.00"},
                {"service_type": "LAB", "description": "Lipid Profile", "quantity": 1, "unit_price": "500.00"},
            ],
        },
        format="json",
    )
    assert inv.status_code == 201
    inv_id = inv.data["id"]
    assert Decimal(inv.data["subtotal"]) == Decimal("1500.00")
    assert Decimal(inv.data["total_amount"]) == Decimal("1450.00")

    issue = acc_client.post(f"/api/v1/billing/invoices/{inv_id}/issue/")
    assert issue.status_code == 200
    assert issue.data["status"] == "ISSUED"

    # Overpayment rejected
    over = acc_client.post(
        f"/api/v1/billing/invoices/{inv_id}/record_payment/",
        {"amount": "2000.00", "payment_method": "CARD"},
        format="json",
    )
    assert over.status_code == 400

    # Partial payment
    p1 = acc_client.post(
        f"/api/v1/billing/invoices/{inv_id}/record_payment/",
        {"amount": "450.00", "payment_method": "UPI", "transaction_ref": "UPI-123"},
        format="json",
    )
    assert p1.status_code == 201
    assert p1.data["invoice"]["status"] == "PARTIALLY_PAID"

    # Remaining balance
    p2 = acc_client.post(
        f"/api/v1/billing/invoices/{inv_id}/record_payment/",
        {"amount": "1000.00", "payment_method": "CARD", "transaction_ref": "CARD-456"},
        format="json",
    )
    assert p2.status_code == 201
    assert p2.data["invoice"]["status"] == "PAID"

    summary = acc_client.get("/api/v1/billing/invoices/summary/")
    assert summary.status_code == 200
    assert Decimal(summary.data["total_revenue"]) >= Decimal("1450.00")


def test_insurance_provider_policy_claim_submit_and_adjudicate(auth_client_for, hospital, patient):
    acc_client = auth_client_for(UserRole.ACCOUNTANT, hospital)

    prov = acc_client.post(
        "/api/v1/insurance/providers/",
        {"code": "STAR-HLTH", "name": "Star Health Insurance", "payer_type": "PRIVATE"},
        format="json",
    ).data

    pol = acc_client.post(
        "/api/v1/insurance/policies/",
        {
            "patient": str(patient.id),
            "provider": prov["id"],
            "policy_number": "POL-887766",
            "coverage_limit": "500000.00",
            "deductible": "5000.00",
            "valid_from": date.today().isoformat(),
            "valid_to": (date.today() + timedelta(days=365)).isoformat(),
        },
        format="json",
    ).data

    inv = acc_client.post(
        "/api/v1/billing/invoices/",
        {
            "patient": str(patient.id),
            "encounter_type": "IPD",
            "items": [{"service_type": "WARD", "description": "ICU Stay", "quantity": 2, "unit_price": "5000.00"}],
        },
        format="json",
    ).data

    claim = acc_client.post(
        "/api/v1/insurance/claims/",
        {"policy": pol["id"], "invoice": inv["id"], "claimed_amount": "10000.00"},
        format="json",
    )
    assert claim.status_code == 201
    cid = claim.data["id"]

    sub = acc_client.post(f"/api/v1/insurance/claims/{cid}/submit/")
    assert sub.status_code == 200
    assert sub.data["status"] == "SUBMITTED"

    adj = acc_client.post(
        f"/api/v1/insurance/claims/{cid}/adjudicate/",
        {"decision": "PARTIALLY_APPROVED", "approved_amount": "8500.00"},
        format="json",
    )
    assert adj.status_code == 200
    assert adj.data["status"] == "PARTIALLY_APPROVED"
    assert Decimal(adj.data["approved_amount"]) == Decimal("8500.00")


def test_inventory_purchase_order_approve_and_receive_goods(auth_client_for, hospital):
    admin_client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    sup = Supplier.objects.create(hospital=hospital, code="SUP-1", name="MedEquip Co", contact_person="Raj", phone="9999999999")
    item = InventoryItem.objects.create(
        hospital=hospital, sku="GLOVE-NIT", name="Nitrile Gloves Box", category="CONSUMABLE", unit="Box", current_stock=5, reorder_level=20, unit_cost=Decimal("250.00")
    )

    po = admin_client.post(
        "/api/v1/inventory/purchase-orders/",
        {
            "supplier": str(sup.id),
            "order_items": [{"item": str(item.id), "quantity_ordered": 50, "unit_cost": "250.00"}],
        },
        format="json",
    )
    assert po.status_code == 201
    po_id = po.data["id"]

    assert admin_client.post(f"/api/v1/inventory/purchase-orders/{po_id}/submit/").status_code == 200
    assert admin_client.post(f"/api/v1/inventory/purchase-orders/{po_id}/approve/").status_code == 200
    recv = admin_client.post(f"/api/v1/inventory/purchase-orders/{po_id}/receive_goods/", {}, format="json")
    assert recv.status_code == 200
    assert recv.data["status"] == "RECEIVED"

    item.refresh_from_db()
    assert item.current_stock == 55
    assert StockTransaction.objects.filter(item=item, transaction_type="IN").exists()


def test_hr_staff_encrypted_bank_attendance_shifts_and_payroll_generation(
    auth_client_for, hospital, department, user_factory
):
    hr_client = auth_client_for(UserRole.HR_MANAGER, hospital)
    staff_user = user_factory(role=UserRole.NURSE, hosp=hospital)

    staff_res = hr_client.post(
        "/api/v1/hr/staff/",
        {
            "user": str(staff_user.id),
            "department": str(department.id),
            "employee_code": "EMP-501",
            "designation": "Senior ICU Nurse",
            "join_date": "2024-01-15",
            "base_salary": "44000.00",
            "bank_account": "HDFC-1234567890",
        },
        format="json",
    )
    assert staff_res.status_code == 201
    assert staff_res.data["bank_account_masked"].endswith("7890")
    staff_id = staff_res.data["id"]
    assert StaffProfile.objects.get(id=staff_id).bank_account_encrypted.startswith("enc::")

    shift = hr_client.post(
        "/api/v1/hr/shifts/",
        {
            "staff": staff_id,
            "shift_name": "MORNING",
            "shift_date": date.today().isoformat(),
            "start_time": "07:00:00",
            "end_time": "15:00:00",
            "ward_or_dept": "ICU-1",
        },
        format="json",
    )
    assert shift.status_code == 201

    att = hr_client.post(
        "/api/v1/hr/attendance/",
        {
            "staff": staff_id,
            "date": date.today().isoformat(),
            "check_in": f"{date.today().isoformat()}T07:00:00Z",
            "check_out": f"{date.today().isoformat()}T17:00:00Z",
            "status": "PRESENT",
        },
        format="json",
    )
    assert att.status_code == 201
    assert Decimal(att.data["hours_worked"]) == Decimal("10.00")

    pr = hr_client.post(
        "/api/v1/hr/payroll-runs/",
        {"payroll_month": date.today().month, "payroll_year": date.today().year},
        format="json",
    )
    assert pr.status_code == 201
    pr_id = pr.data["id"]

    gen = hr_client.post(f"/api/v1/hr/payroll-runs/{pr_id}/generate_payslips/")
    assert gen.status_code == 200
    assert gen.data["status"] == "PROCESSED"
    assert len(gen.data["payslips"]) == 1
    assert Decimal(gen.data["total_net"]) > Decimal("0.00")

    paid = hr_client.post(f"/api/v1/hr/payroll-runs/{pr_id}/approve_and_pay/")
    assert paid.status_code == 200
    assert paid.data["status"] == "PAID"

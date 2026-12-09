"""Deep integration tests for Billing, Insurance, Procurement, and HR/Payroll workflows."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.hr.models import AttendanceRecord, StaffProfile
from apps.inventory.models import InventoryItem, StockTransaction, Supplier
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_billing_multi_payment_settlement_and_summary_reconciliation(auth_client_for, hospital, patient):
    acc = auth_client_for(UserRole.ACCOUNTANT, hospital)

    inv = acc.post(
        "/api/v1/billing/invoices/",
        {
            "patient": str(patient.id),
            "encounter_type": "IPD",
            "discount_amount": "500.00",
            "tax_amount": "225.00",
            "due_date": (date.today() + timedelta(days=15)).isoformat(),
            "items": [
                {"service_type": "SURGERY", "description": "OT Theatre Fee", "quantity": 1, "unit_price": "4000.00"},
                {"service_type": "WARD", "description": "ICU Bed x2", "quantity": 2, "unit_price": "1500.00"},
            ],
        },
        format="json",
    ).data
    assert Decimal(inv["subtotal"]) == Decimal("7000.00")
    assert Decimal(inv["total_amount"]) == Decimal("6725.00")

    acc.post(f"/api/v1/billing/invoices/{inv['id']}/issue/")
    p1 = acc.post(
        f"/api/v1/billing/invoices/{inv['id']}/record_payment/",
        {"amount": "2725.00", "payment_method": "UPI", "transaction_ref": "UPI-DEEP-1"},
        format="json",
    )
    assert p1.status_code == 201
    assert p1.data["invoice"]["status"] == "PARTIALLY_PAID"

    p2 = acc.post(
        f"/api/v1/billing/invoices/{inv['id']}/record_payment/",
        {"amount": "4000.00", "payment_method": "BANK_TRANSFER", "transaction_ref": "NEFT-DEEP-2"},
        format="json",
    )
    assert p2.status_code == 201
    assert p2.data["invoice"]["status"] == "PAID"

    # Further payment on PAID invoice rejected
    p3 = acc.post(
        f"/api/v1/billing/invoices/{inv['id']}/record_payment/",
        {"amount": "1.00", "payment_method": "CASH"},
        format="json",
    )
    assert p3.status_code == 400


def test_inventory_multi_item_po_and_stock_ledger_audit(auth_client_for, hospital):
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    sup = Supplier.objects.create(hospital=hospital, code="SUP-DEEP", name="MedLine India", phone="9911223344")
    it1 = InventoryItem.objects.create(
        hospital=hospital, sku="IV-CATH-18G", name="IV Cannula 18G", category="CONSUMABLE", unit="Box", current_stock=12, reorder_level=20, unit_cost=Decimal("180.00")
    )
    it2 = InventoryItem.objects.create(
        hospital=hospital, sku="SAL-500", name="Normal Saline 500mL", category="CONSUMABLE", unit="Bottle", current_stock=30, reorder_level=50, unit_cost=Decimal("45.00")
    )

    po = admin.post(
        "/api/v1/inventory/purchase-orders/",
        {
            "supplier": str(sup.id),
            "order_items": [
                {"item": str(it1.id), "quantity_ordered": 25, "unit_cost": "180.00"},
                {"item": str(it2.id), "quantity_ordered": 100, "unit_cost": "45.00"},
            ],
        },
        format="json",
    ).data
    assert Decimal(po["total_amount"]) == Decimal("9000.00")

    admin.post(f"/api/v1/inventory/purchase-orders/{po['id']}/submit/")
    admin.post(f"/api/v1/inventory/purchase-orders/{po['id']}/approve/")
    recv = admin.post(f"/api/v1/inventory/purchase-orders/{po['id']}/receive_goods/", {}, format="json")
    assert recv.status_code == 200

    it1.refresh_from_db()
    it2.refresh_from_db()
    assert it1.current_stock == Decimal("37.00")
    assert it2.current_stock == Decimal("130.00")
    assert StockTransaction.objects.filter(transaction_type="IN", item__in=[it1, it2]).count() == 2


def test_hr_attendance_autocalculates_hours_and_generates_multi_staff_payroll(
    auth_client_for, hospital, department, user_factory
):
    hr = auth_client_for(UserRole.HR_MANAGER, hospital)
    profiles = []
    for idx, sal in enumerate((Decimal("40000.00"), Decimal("52000.00")), start=1):
        u = user_factory(role=UserRole.NURSE, hosp=hospital)
        sp = StaffProfile.objects.create(
            hospital=hospital,
            user=u,
            department=department,
            employee_code=f"EMP-HR-{idx}",
            designation="Critical Care Nurse",
            join_date=date(2023, 6, 1),
            base_salary=sal,
        )
        profiles.append(sp)

    start_dt = timezone.now().replace(hour=8, minute=0, second=0, microsecond=0)
    rec = AttendanceRecord.objects.create(
        hospital=hospital,
        staff=profiles[0],
        date=date.today(),
        check_in=start_dt,
        check_out=start_dt + timedelta(hours=8, minutes=30),
        status="PRESENT",
    )
    assert rec.hours_worked == Decimal("8.50")

    run = hr.post("/api/v1/hr/payroll-runs/", {"payroll_month": 9, "payroll_year": 2026}, format="json").data
    gen = hr.post(f"/api/v1/hr/payroll-runs/{run['id']}/generate_payslips/", {}, format="json")
    assert gen.status_code == 200
    assert gen.data["payslip_count"] >= 2
    assert Decimal(gen.data["total_net"]) > Decimal("0.00")

    paid = hr.post(f"/api/v1/hr/payroll-runs/{run['id']}/approve_and_pay/", {}, format="json")
    assert paid.status_code == 200
    assert paid.data["status"] == "PAID"

"""Tests for accounts receivable aging buckets, dunning escalation stages, and portals."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.billing.dunning_service import classify_dunning_stage, compute_receivables_aging
from apps.billing.models import Invoice, InvoiceLineItem

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "days_past_due,expected_stage",
    [
        (-5, "CURRENT"),
        (0, "CURRENT"),
        (1, "SOFT_REMINDER"),
        (15, "SOFT_REMINDER"),
        (16, "SECOND_NOTICE"),
        (30, "SECOND_NOTICE"),
        (31, "FINAL_NOTICE"),
        (60, "FINAL_NOTICE"),
        (61, "COLLECTION_REVIEW"),
        (120, "COLLECTION_REVIEW"),
    ],
)
def test_dunning_stage_thresholds(days_past_due: int, expected_stage: str):
    assert classify_dunning_stage(days_past_due) == expected_stage


def test_receivables_aging_aggregates_buckets_and_action_queue(auth_client_for, hospital, patient):
    today = date.today()
    scenarios = [
        (today + timedelta(days=5), Decimal("500.00"), "ISSUED"),
        (today - timedelta(days=10), Decimal("1000.00"), "OVERDUE"),
        (today - timedelta(days=45), Decimal("2000.00"), "PARTIALLY_PAID"),
        (today - timedelta(days=75), Decimal("3000.00"), "OVERDUE"),
        (today - timedelta(days=110), Decimal("4000.00"), "OVERDUE"),
    ]
    for due, amt, st in scenarios:
        inv = Invoice.objects.create(hospital=hospital, patient=patient, due_date=due, status=st)
        InvoiceLineItem.objects.create(
            invoice=inv,
            service_type="WARD",
            description="Aging Test Charge",
            quantity=Decimal("1.00"),
            unit_price=amt,
        )

    report = compute_receivables_aging(str(hospital.id), as_of_date=today)
    assert Decimal(report["total_outstanding"]) == Decimal("10500.00")
    assert report["overdue_invoices_count"] == 4
    assert report["buckets"]["current"]["count"] == 1
    assert report["buckets"]["days_1_30"]["count"] == 1
    assert report["buckets"]["days_31_60"]["count"] == 1
    assert report["buckets"]["days_61_90"]["count"] == 1
    assert report["buckets"]["days_90_plus"]["count"] == 1

    acc = auth_client_for(UserRole.ACCOUNTANT, hospital)
    res = acc.get("/api/v1/billing/invoices/aging-report/")
    assert res.status_code == 200
    assert Decimal(res.data["total_outstanding"]) == Decimal("10500.00")

    pt = auth_client_for(UserRole.PATIENT, hospital)
    assert pt.get("/api/v1/billing/invoices/aging-report/").status_code == 403

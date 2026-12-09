"""Accounts receivable aging buckets and overdue dunning stage analytics for Billing."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from django.utils import timezone

from apps.billing.models import Invoice


def classify_dunning_stage(days_past_due: int) -> str:
    """Return structured accounts receivable follow-up stage based on days overdue."""
    if days_past_due <= 0:
        return "CURRENT"
    if days_past_due <= 15:
        return "SOFT_REMINDER"
    if days_past_due <= 30:
        return "SECOND_NOTICE"
    if days_past_due <= 60:
        return "FINAL_NOTICE"
    return "COLLECTION_REVIEW"


def compute_receivables_aging(
    hospital_id: str | None = None,
    as_of_date: date | None = None,
) -> dict[str, Any]:
    """Aggregate unpaid issued/overdue invoices into standard AR aging buckets."""
    ref_date = as_of_date or timezone.localdate()
    qs = (
        Invoice.objects.select_related("patient")
        .filter(is_active=True, status__in=["ISSUED", "PARTIALLY_PAID", "OVERDUE"])
    )
    if hospital_id:
        qs = qs.filter(hospital_id=hospital_id)

    buckets: dict[str, dict[str, Any]] = {
        "current": {"count": 0, "amount": Decimal("0.00")},
        "days_1_30": {"count": 0, "amount": Decimal("0.00")},
        "days_31_60": {"count": 0, "amount": Decimal("0.00")},
        "days_61_90": {"count": 0, "amount": Decimal("0.00")},
        "days_90_plus": {"count": 0, "amount": Decimal("0.00")},
    }
    action_queue: list[dict[str, Any]] = []
    total_outstanding = Decimal("0.00")

    for inv in qs.order_by("due_date", "created_at"):
        bal = max(Decimal("0.00"), inv.balance_due)
        if bal <= Decimal("0.00"):
            continue
        total_outstanding += bal
        due = inv.due_date or ref_date
        days_past_due = (ref_date - due).days

        if days_past_due <= 0:
            key = "current"
        elif days_past_due <= 30:
            key = "days_1_30"
        elif days_past_due <= 60:
            key = "days_31_60"
        elif days_past_due <= 90:
            key = "days_61_90"
        else:
            key = "days_90_plus"

        buckets[key]["count"] += 1
        buckets[key]["amount"] += bal

        if days_past_due > 0:
            action_queue.append(
                {
                    "invoice_id": str(inv.id),
                    "invoice_number": inv.invoice_number,
                    "patient_name": f"{inv.patient.first_name} {inv.patient.last_name}".strip(),
                    "due_date": due.isoformat(),
                    "days_past_due": days_past_due,
                    "balance_due": str(bal.quantize(Decimal("0.01"))),
                    "dunning_stage": classify_dunning_stage(days_past_due),
                }
            )

    serialized_buckets = {
        k: {"count": v["count"], "amount": str(v["amount"].quantize(Decimal("0.01")))}
        for k, v in buckets.items()
    }
    return {
        "as_of_date": ref_date.isoformat(),
        "total_outstanding": str(total_outstanding.quantize(Decimal("0.01"))),
        "overdue_invoices_count": len(action_queue),
        "buckets": serialized_buckets,
        "action_queue": action_queue[:50],
    }

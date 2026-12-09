"""Formulary therapeutic class coverage, zero-stock audit, and expiry horizon service."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.utils import timezone

from apps.pharmacy.models import Medicine, MedicineBatch


def build_formulary_audit_report(hospital_id: str | None = None) -> dict[str, Any]:
    """Audit active pharmacy SKUs, batch expiry bands (0-30d, 31-90d, 91-180d), and zero-stock criticals."""
    today = timezone.localdate()
    med_qs = Medicine.objects.filter(is_active=True)
    batch_qs = MedicineBatch.objects.select_related("medicine").filter(is_active=True, quantity_remaining__gt=0)

    if hospital_id:
        med_qs = med_qs.filter(hospital_id=hospital_id)
        batch_qs = batch_qs.filter(hospital_id=hospital_id)

    total_skus = med_qs.count()
    zero_stock_skus = []
    below_reorder_skus = []
    total_retail_value = Decimal("0.00")
    by_category: dict[str, dict[str, Any]] = {}

    for med in med_qs:
        val = Decimal(med.current_stock) * Decimal(med.unit_price)
        total_retail_value += val
        cat = med.category or "GENERAL"
        bucket = by_category.setdefault(cat, {"category": cat, "skus": 0, "units": 0, "valuation": Decimal("0.00")})
        bucket["skus"] += 1
        bucket["units"] += int(med.current_stock)
        bucket["valuation"] += val

        if med.current_stock == 0:
            zero_stock_skus.append({"id": str(med.id), "sku": med.sku, "name": med.name, "category": cat})
        elif med.current_stock <= med.reorder_level:
            below_reorder_skus.append(
                {
                    "id": str(med.id),
                    "sku": med.sku,
                    "name": med.name,
                    "current_stock": med.current_stock,
                    "reorder_level": med.reorder_level,
                }
            )

    expiry_bands = {
        "already_expired": {"batches": 0, "units": 0},
        "days_0_30": {"batches": 0, "units": 0},
        "days_31_90": {"batches": 0, "units": 0},
        "days_91_180": {"batches": 0, "units": 0},
    }
    for b in batch_qs:
        delta = (b.expiry_date - today).days
        if delta < 0:
            key = "already_expired"
        elif delta <= 30:
            key = "days_0_30"
        elif delta <= 90:
            key = "days_31_90"
        elif delta <= 180:
            key = "days_91_180"
        else:
            continue
        expiry_bands[key]["batches"] += 1
        expiry_bands[key]["units"] += int(b.quantity_remaining)

    categories_out = [
        {
            "category": v["category"],
            "skus": v["skus"],
            "units": v["units"],
            "valuation": str(v["valuation"].quantize(Decimal("0.01"))),
        }
        for v in sorted(by_category.values(), key=lambda x: x["valuation"], reverse=True)
    ]

    return {
        "as_of_date": today.isoformat(),
        "total_skus": total_skus,
        "zero_stock_count": len(zero_stock_skus),
        "below_reorder_count": len(below_reorder_skus),
        "total_retail_valuation": str(total_retail_value.quantize(Decimal("0.01"))),
        "zero_stock_skus": zero_stock_skus[:25],
        "below_reorder_skus": below_reorder_skus[:25],
        "expiry_risk_bands": expiry_bands,
        "category_breakdown": categories_out,
    }

"""Clinical Cohort, Length-of-Stay (LOS), SLA, and Pharmacy ABC/VED classification analytics."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db.models import Count
from django.utils import timezone

from apps.ipd.models import IPDAdmission
from apps.laboratory.models import LabOrder
from apps.pharmacy.models import Medicine
from apps.radiology.models import RadiologyOrder


def compute_clinical_cohort_metrics(hospital_id: str | None = None) -> dict[str, Any]:
    """Compute IPD Length-of-Stay (LOS), admission-type distribution, and diagnostic SLA compliance."""
    ipd_qs = IPDAdmission.objects.filter(is_active=True)
    lab_qs = LabOrder.objects.filter(is_active=True)
    rad_qs = RadiologyOrder.objects.filter(is_active=True)

    if hospital_id:
        ipd_qs = ipd_qs.filter(hospital_id=hospital_id)
        lab_qs = lab_qs.filter(hospital_id=hospital_id)
        rad_qs = rad_qs.filter(hospital_id=hospital_id)

    discharged = ipd_qs.filter(status="DISCHARGED", actual_discharge_at__isnull=False)
    los_days_list: list[float] = []
    for adm in discharged:
        delta = (adm.actual_discharge_at - adm.admitted_at).total_seconds() / 86400.0
        los_days_list.append(max(0.1, round(delta, 2)))

    avg_los_days = round(sum(los_days_list) / len(los_days_list), 2) if los_days_list else 0.0
    max_los_days = round(max(los_days_list), 2) if los_days_list else 0.0

    by_admission_type = list(
        ipd_qs.values("admission_type")
        .annotate(total=Count("id"))
        .order_by("admission_type")
    )

    total_labs = lab_qs.count()
    verified_labs = lab_qs.filter(status__in=["COMPLETED", "VERIFIED"]).count()
    stat_labs = lab_qs.filter(priority="STAT").count()
    total_rads = rad_qs.count()
    reported_rads = rad_qs.filter(status__in=["COMPLETED", "REPORTED"]).count()

    return {
        "generated_at": timezone.now().isoformat(),
        "ipd_cohorts": {
            "total_admissions": ipd_qs.count(),
            "discharged_count": discharged.count(),
            "avg_length_of_stay_days": avg_los_days,
            "max_length_of_stay_days": max_los_days,
            "by_admission_type": by_admission_type,
        },
        "diagnostics_turnaround": {
            "total_lab_orders": total_labs,
            "completed_or_verified_labs": verified_labs,
            "lab_completion_rate_pct": round((verified_labs / total_labs) * 100.0, 1) if total_labs else 0.0,
            "stat_lab_orders": stat_labs,
            "total_radiology_orders": total_rads,
            "completed_or_reported_radiology": reported_rads,
            "radiology_completion_rate_pct": round((reported_rads / total_rads) * 100.0, 1) if total_rads else 0.0,
        },
    }


def compute_pharmacy_abc_ved(hospital_id: str | None = None) -> dict[str, Any]:
    """Classify hospital medicines into ABC (inventory value) and VED (clinical criticality) matrix."""
    meds_qs = Medicine.objects.filter(is_active=True)
    if hospital_id:
        meds_qs = meds_qs.filter(hospital_id=hospital_id)

    items: list[dict[str, Any]] = []
    total_inventory_value = Decimal("0.00")
    for med in meds_qs:
        stock_val = Decimal(med.current_stock) * Decimal(med.unit_price)
        total_inventory_value += stock_val
        cat_upper = (med.category or "").upper()
        if any(k in cat_upper for k in ("ANTIBIOTIC", "CARDIO", "RESPIRATORY", "EMERGENCY", "INSULIN")):
            ved = "V"  # Vital
        elif any(k in cat_upper for k in ("ANALGESIC", "ANTIDIABETIC", "GASTRO", "IV")):
            ved = "E"  # Essential
        else:
            ved = "D"  # Desirable
        items.append(
            {
                "id": str(med.id),
                "sku": med.sku,
                "name": med.name,
                "category": med.category,
                "current_stock": med.current_stock,
                "reorder_level": med.reorder_level,
                "unit_price": float(med.unit_price),
                "stock_value": float(stock_val.quantize(Decimal("0.01"))),
                "ved_class": ved,
                "is_low_stock": med.current_stock <= med.reorder_level,
            }
        )

    items.sort(key=lambda x: x["stock_value"], reverse=True)
    cumulative = 0.0
    total_val_float = float(total_inventory_value) or 1.0
    class_counts = {"A": 0, "B": 0, "C": 0}
    for item in items:
        cumulative += item["stock_value"]
        pct = (cumulative / total_val_float) * 100.0
        if pct <= 70.0 or item == items[0]:
            abc = "A"
        elif pct <= 90.0:
            abc = "B"
        else:
            abc = "C"
        item["abc_class"] = abc
        item["abc_ved_matrix"] = f"{abc}{item['ved_class']}"
        class_counts[abc] += 1

    return {
        "total_skus": len(items),
        "total_inventory_value": float(total_inventory_value.quantize(Decimal("0.01"))),
        "abc_counts": class_counts,
        "low_stock_skus": sum(1 for i in items if i["is_low_stock"]),
        "items": items[:100],
    }

"""Executive operational KPI & utilization report builders for MediCore."""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.db.models import Sum
from django.utils import timezone

from apps.appointments.models import Appointment
from apps.billing.models import Invoice, Payment
from apps.emergency.models import EmergencyVisit
from apps.hospitals.models import Department
from apps.ipd.models import IPDAdmission
from apps.laboratory.models import LabOrder
from apps.wards.models import Bed


def build_executive_telemetry(hospital_id: str | None = None, lookback_days: int = 30) -> dict[str, Any]:
    """Compile executive hospital telemetry including bed turnover, ALOS, collection rate, and department utilization."""
    since_dt = timezone.now() - timedelta(days=lookback_days)
    since_date = since_dt.date()

    appt_qs = Appointment.objects.filter(is_active=True, scheduled_date__gte=since_date)
    ipd_qs = IPDAdmission.objects.filter(is_active=True, admitted_at__gte=since_dt)
    discharged_qs = IPDAdmission.objects.filter(
        is_active=True,
        status="DISCHARGED",
        actual_discharge_at__isnull=False,
        actual_discharge_at__gte=since_dt,
    )
    er_qs = EmergencyVisit.objects.filter(is_active=True, created_at__gte=since_dt)
    inv_qs = Invoice.objects.filter(is_active=True, created_at__gte=since_dt)
    pay_qs = Payment.objects.filter(is_active=True, paid_at__gte=since_dt)
    bed_qs = Bed.objects.filter(is_active=True)
    lab_qs = LabOrder.objects.filter(is_active=True, created_at__gte=since_dt)
    dept_qs = Department.objects.filter(is_active=True)

    if hospital_id:
        appt_qs = appt_qs.filter(hospital_id=hospital_id)
        ipd_qs = ipd_qs.filter(hospital_id=hospital_id)
        discharged_qs = discharged_qs.filter(hospital_id=hospital_id)
        er_qs = er_qs.filter(hospital_id=hospital_id)
        inv_qs = inv_qs.filter(hospital_id=hospital_id)
        pay_qs = pay_qs.filter(hospital_id=hospital_id)
        bed_qs = bed_qs.filter(hospital_id=hospital_id)
        lab_qs = lab_qs.filter(hospital_id=hospital_id)
        dept_qs = dept_qs.filter(hospital_id=hospital_id)

    total_beds = bed_qs.count()
    occupied_beds = bed_qs.filter(status="OCCUPIED").count()
    discharged_count = discharged_qs.count()

    los_days_list = [
        max(0.1, (adm.actual_discharge_at - adm.admitted_at).total_seconds() / 86400.0)
        for adm in discharged_qs.only("admitted_at", "actual_discharge_at")
    ]
    avg_los = round(sum(los_days_list) / len(los_days_list), 2) if los_days_list else 0.0
    bed_turnover_ratio = round(discharged_count / total_beds, 2) if total_beds else 0.0
    occupancy_pct = round((occupied_beds / total_beds) * 100.0, 2) if total_beds else 0.0

    total_appts = appt_qs.count()
    noshows = appt_qs.filter(status="NO_SHOW").count()
    completed_appts = appt_qs.filter(status="COMPLETED").count()
    noshow_rate_pct = round((noshows / total_appts) * 100.0, 2) if total_appts else 0.0

    billed_total = inv_qs.aggregate(s=Sum("total_amount"))["s"] or Decimal("0.00")
    collected_total = pay_qs.aggregate(s=Sum("amount"))["s"] or Decimal("0.00")
    collection_efficiency_pct = (
        round(float(collected_total / billed_total) * 100.0, 2) if billed_total > 0 else 0.0
    )

    total_labs = lab_qs.count()
    verified_labs = lab_qs.filter(status="VERIFIED").count()
    stat_labs = lab_qs.filter(priority="STAT").count()

    dept_breakdown = []
    for dept in dept_qs.order_by("name")[:20]:
        d_appts = appt_qs.filter(department=dept).count()
        d_ipd = ipd_qs.filter(department=dept).count()
        dept_breakdown.append(
            {
                "department_id": str(dept.id),
                "department_code": dept.code,
                "department_name": dept.name,
                "appointments": d_appts,
                "admissions": d_ipd,
                "total_encounters": d_appts + d_ipd,
            }
        )

    er_critical = er_qs.filter(triage_assessments__esi_level__lte=2).distinct().count()

    return {
        "generated_at": timezone.now().isoformat(),
        "lookback_days": lookback_days,
        "bed_metrics": {
            "total_beds": total_beds,
            "occupied_beds": occupied_beds,
            "occupancy_pct": occupancy_pct,
            "discharged_count": discharged_count,
            "bed_turnover_ratio": bed_turnover_ratio,
            "avg_length_of_stay_days": avg_los,
        },
        "outpatient_metrics": {
            "total_appointments": total_appts,
            "completed_appointments": completed_appts,
            "noshow_count": noshows,
            "noshow_rate_pct": noshow_rate_pct,
        },
        "emergency_metrics": {
            "total_er_visits": er_qs.count(),
            "esi_1_2_critical_cases": er_critical,
        },
        "diagnostics_metrics": {
            "total_lab_orders": total_labs,
            "verified_lab_orders": verified_labs,
            "stat_lab_orders": stat_labs,
            "lab_completion_pct": round((verified_labs / total_labs) * 100.0, 2) if total_labs else 0.0,
        },
        "revenue_cycle_metrics": {
            "billed_amount": str(billed_total.quantize(Decimal("0.01"))),
            "collected_amount": str(collected_total.quantize(Decimal("0.01"))),
            "collection_efficiency_pct": collection_efficiency_pct,
        },
        "department_utilization": dept_breakdown,
    }

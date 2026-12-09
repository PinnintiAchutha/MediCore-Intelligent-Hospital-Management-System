"""Hospital patient flow funnel and stage throughput analytics service."""
from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.utils import timezone

from apps.appointments.models import Appointment
from apps.emergency.models import EmergencyVisit
from apps.ipd.models import DischargeSummary, IPDAdmission
from apps.opd.models import OPDVisit
from apps.surgery.models import SurgerySchedule


def compute_patient_flow_funnel(hospital_id: str | None = None, days: int = 30) -> dict[str, Any]:
    """Compute longitudinal patient flow volume across appointments, OPD, ER, IPD, OT, and discharge."""
    since_dt = timezone.now() - timedelta(days=days)
    since_date = since_dt.date()

    appt_qs = Appointment.objects.filter(is_active=True, scheduled_date__gte=since_date)
    opd_qs = OPDVisit.objects.filter(is_active=True, created_at__gte=since_dt)
    er_qs = EmergencyVisit.objects.filter(is_active=True, created_at__gte=since_dt)
    ipd_qs = IPDAdmission.objects.filter(is_active=True, admitted_at__gte=since_dt)
    surg_qs = SurgerySchedule.objects.filter(is_active=True, scheduled_start__gte=since_dt)
    ds_qs = DischargeSummary.objects.filter(is_active=True, is_finalized=True, created_at__gte=since_dt)

    if hospital_id:
        appt_qs = appt_qs.filter(hospital_id=hospital_id)
        opd_qs = opd_qs.filter(hospital_id=hospital_id)
        er_qs = er_qs.filter(hospital_id=hospital_id)
        ipd_qs = ipd_qs.filter(hospital_id=hospital_id)
        surg_qs = surg_qs.filter(hospital_id=hospital_id)
        ds_qs = ds_qs.filter(hospital_id=hospital_id)

    scheduled_appts = appt_qs.count()
    completed_appts = appt_qs.filter(status="COMPLETED").count()
    opd_total = opd_qs.count()
    er_total = er_qs.count()
    ipd_total = ipd_qs.count()
    ipd_from_er = ipd_qs.filter(admission_type="EMERGENCY").count()
    surg_total = surg_qs.count()
    surg_completed = surg_qs.filter(status="COMPLETED").count()
    finalized_discharges = ds_qs.count()

    # Hour-of-day ER arrival histogram (24 buckets aggregated into 6 x 4-hour blocks)
    blocks = {
        "00:00-03:59": 0,
        "04:00-07:59": 0,
        "08:00-11:59": 0,
        "12:00-15:59": 0,
        "16:00-19:59": 0,
        "20:00-23:59": 0,
    }
    block_keys = list(blocks.keys())
    for ts in er_qs.values_list("created_at", flat=True):
        hr = timezone.localtime(ts).hour
        blocks[block_keys[min(5, hr // 4)]] += 1

    er_to_ipd_rate = round((ipd_from_er / er_total) * 100.0, 2) if er_total else 0.0
    appt_completion_rate = round((completed_appts / scheduled_appts) * 100.0, 2) if scheduled_appts else 0.0
    discharge_completion_rate = round((finalized_discharges / ipd_total) * 100.0, 2) if ipd_total else 0.0

    stages = [
        {"stage": "Appointments Scheduled", "count": scheduled_appts},
        {"stage": "OPD Consultations", "count": opd_total},
        {"stage": "Emergency Intakes", "count": er_total},
        {"stage": "IPD Admissions", "count": ipd_total},
        {"stage": "Surgeries Scheduled", "count": surg_total},
        {"stage": "Finalized Discharges", "count": finalized_discharges},
    ]

    return {
        "lookback_days": days,
        "generated_at": timezone.now().isoformat(),
        "stages": stages,
        "conversion_rates": {
            "appointment_completion_pct": appt_completion_rate,
            "er_to_ipd_conversion_pct": er_to_ipd_rate,
            "ipd_discharge_finalization_pct": discharge_completion_rate,
            "surgery_completion_pct": round((surg_completed / surg_total) * 100.0, 2) if surg_total else 0.0,
        },
        "er_intake_by_time_block": [{"window": k, "visits": v} for k, v in blocks.items()],
    }

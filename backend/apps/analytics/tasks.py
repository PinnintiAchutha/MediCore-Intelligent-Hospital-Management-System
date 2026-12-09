"""Celery background tasks for generating nightly hospital analytics ReportSnapshots."""
from __future__ import annotations

from celery import shared_task
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.analytics.models import ReportSnapshot
from apps.analytics.services import build_dashboard_payload
from apps.hospitals.models import Hospital


@shared_task(name="analytics.generate_daily_hospital_snapshots")
def generate_daily_hospital_snapshots() -> dict[str, int]:
    """Persist daily operational/clinical summary snapshots per active hospital."""
    today = timezone.localdate().isoformat()
    created_count = 0
    for hosp in Hospital.objects.filter(is_active=True):
        actor = (
            User.objects.filter(hospital=hosp, role=UserRole.HOSPITAL_ADMIN, is_active=True).first()
            or User.objects.filter(role=UserRole.SUPER_ADMIN, is_active=True).first()
        )
        if actor is None:
            continue
        payload = build_dashboard_payload(actor, requested_hospital_id=str(hosp.id))
        ReportSnapshot.objects.create(
            hospital=hosp,
            report_type="DAILY_OPERATIONAL",
            title=f"Daily Snapshot {hosp.code} ({today})",
            parameters_json={"date": today, "hospital_code": hosp.code},
            summary_json={"kpi_cards": payload["kpi_cards"], "summary": payload["summary"]},
            generated_by=actor,
        )
        created_count += 1
    return {"snapshots_created": created_count}

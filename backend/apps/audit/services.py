"""Security posture scorecard and compliance telemetry service for MediCore."""
from __future__ import annotations

from typing import Any

from apps.accounts.models import User
from apps.audit.models import AuditLog, SecurityAlert
from apps.hospitals.models import Hospital


def compute_security_posture(hospital_id: str | None = None) -> dict[str, Any]:
    """Compute a dynamic security posture scorecard from live database telemetry."""
    users_qs = User.objects.filter(is_active=True)
    alerts_qs = SecurityAlert.objects.all()
    logs_qs = AuditLog.objects.all()

    if hospital_id:
        users_qs = users_qs.filter(hospital_id=hospital_id)
        alerts_qs = alerts_qs.filter(hospital_id=hospital_id)
        logs_qs = logs_qs.filter(hospital_id=hospital_id)

    total_users = users_qs.count()
    mfa_users = users_qs.filter(mfa_enabled=True).count()
    locked_users = sum(1 for u in users_qs if u.is_locked)
    unresolved_critical = alerts_qs.filter(is_resolved=False, severity="CRITICAL").count()
    unresolved_high = alerts_qs.filter(is_resolved=False, severity="HIGH").count()
    failed_logins = logs_qs.filter(action="AUTH_LOGIN_FAILED").count()

    score = 100
    score -= min(30, unresolved_critical * 15)
    score -= min(20, unresolved_high * 5)
    score -= min(15, locked_users * 3)
    if total_users > 0 and (mfa_users / total_users) < 0.25:
        score -= 10
    score = max(0, score)

    grade = "A" if score >= 90 else ("B" if score >= 75 else ("C" if score >= 60 else "D"))
    return {
        "score": score,
        "grade": grade,
        "total_active_users": total_users,
        "mfa_adoption_pct": round((mfa_users / total_users) * 100, 1) if total_users else 0.0,
        "currently_locked_accounts": locked_users,
        "unresolved_critical_alerts": unresolved_critical,
        "unresolved_high_alerts": unresolved_high,
        "total_failed_logins_logged": failed_logins,
        "total_audit_events": logs_qs.count(),
        "hospitals_monitored": 1 if hospital_id else Hospital.objects.filter(is_active=True).count(),
    }

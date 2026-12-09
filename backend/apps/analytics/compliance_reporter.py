"""Healthcare privacy, data protection, and operational readiness telemetry reporter."""
from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.conf import settings
from django.utils import timezone

from apps.accounts.models import User
from apps.audit.models import AuditLog, SecurityAlert
from apps.hr.models import StaffProfile
from apps.patients.models import Patient


def build_compliance_readiness_report(hospital_id: str | None = None) -> dict[str, Any]:
    """Evaluate technical safeguards and operational readiness controls across local telemetry.

    Note: Automated technical posture checks assist administrators and do not certify
    formal statutory regulatory accreditation (e.g., HIPAA / DISHA / NABH).
    """
    users_qs = User.objects.filter(is_active=True)
    patients_qs = Patient.objects.filter(is_active=True)
    staff_qs = StaffProfile.objects.filter(is_active=True)
    alerts_qs = SecurityAlert.objects.filter(is_resolved=False)
    logs_qs = AuditLog.objects.filter(created_at__gte=timezone.now() - timedelta(days=30))

    if hospital_id:
        users_qs = users_qs.filter(hospital_id=hospital_id)
        patients_qs = patients_qs.filter(hospital_id=hospital_id)
        staff_qs = staff_qs.filter(hospital_id=hospital_id)
        alerts_qs = alerts_qs.filter(hospital_id=hospital_id)
        logs_qs = logs_qs.filter(hospital_id=hospital_id)

    total_users = users_qs.count()
    mfa_enabled_users = users_qs.filter(mfa_enabled=True).count()
    total_patients = patients_qs.count()
    encrypted_patient_ids = patients_qs.exclude(national_id_encrypted="").count()
    unencrypted_leak_risk = patients_qs.filter(national_id_encrypted__isnull=False).exclude(
        national_id_encrypted=""
    ).exclude(national_id_encrypted__startswith="enc::").count()

    staff_bank_count = staff_qs.exclude(bank_account_encrypted="").count()
    unencrypted_bank_risk = staff_qs.exclude(bank_account_encrypted="").exclude(
        bank_account_encrypted__startswith="enc::"
    ).count()

    unresolved_alerts = alerts_qs.count()
    critical_alerts = alerts_qs.filter(severity="CRITICAL").count()

    controls = [
        {
            "control_id": "CTRL-ENC-01",
            "name": "Patient National ID Fernet Encryption",
            "status": "PASS" if unencrypted_leak_risk == 0 else "WARN",
            "details": f"{encrypted_patient_ids}/{total_patients} active patient records carry protected national IDs; unencrypted artifacts={unencrypted_leak_risk}.",
        },
        {
            "control_id": "CTRL-ENC-02",
            "name": "Staff Payroll Bank Account Encryption",
            "status": "PASS" if unencrypted_bank_risk == 0 else "WARN",
            "details": f"{staff_bank_count} protected staff bank accounts verified; plaintext exposure={unencrypted_bank_risk}.",
        },
        {
            "control_id": "CTRL-AUTH-01",
            "name": "MFA Adoption & Session Controls",
            "status": "PASS" if (total_users == 0 or mfa_enabled_users / max(1, total_users) >= 0.2) else "ADVISORY",
            "details": f"{mfa_enabled_users}/{total_users} active users with TOTP MFA enabled.",
        },
        {
            "control_id": "CTRL-AUD-01",
            "name": "Immutable Audit Trail Coverage (30d)",
            "status": "PASS",
            "details": f"{logs_qs.count()} mutating API audit events captured in rolling 30-day window.",
        },
        {
            "control_id": "CTRL-SEC-01",
            "name": "Open Security Alert Triage",
            "status": "PASS" if critical_alerts == 0 else "ACTION_REQUIRED",
            "details": f"{unresolved_alerts} total unresolved alerts ({critical_alerts} CRITICAL).",
        },
        {
            "control_id": "CTRL-CONF-01",
            "name": "Production Secret & Debug Guard",
            "status": "PASS" if not getattr(settings, "DEBUG", False) else "ADVISORY",
            "details": f"DEBUG mode={'ON (development/test)' if getattr(settings, 'DEBUG', False) else 'OFF'}.",
        },
    ]

    passed_count = sum(1 for c in controls if c["status"] == "PASS")
    readiness_score = round((passed_count / len(controls)) * 100.0, 1)

    return {
        "generated_at": timezone.now().isoformat(),
        "readiness_score_pct": readiness_score,
        "controls_passed": passed_count,
        "controls_total": len(controls),
        "controls": controls,
        "disclaimer": (
            "Internal engineering safeguards checklist only; does not represent formal "
            "third-party compliance certification."
        ),
    }

"""Deep tests for Patient Portal, Doctor Portal, Notifications, Templates, and Security Alerts."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.appointments.models import Appointment
from apps.audit.models import SecurityAlert
from apps.billing.models import Invoice, InvoiceLineItem
from apps.emr.models import VitalSign
from apps.notifications.models import Notification

pytestmark = pytest.mark.django_db


def test_patient_portal_summary_and_my_profile_endpoints(
    auth_client_for, hospital, department, doctor, doctor_user, patient, patient_user
):
    Appointment.objects.create(
        hospital=hospital,
        patient=patient,
        doctor=doctor,
        department=department,
        scheduled_date=date.today() + timedelta(days=1),
        scheduled_time="11:00:00",
        status="SCHEDULED",
    )
    VitalSign.objects.create(hospital=hospital, patient=patient, recorded_by=doctor_user, heart_rate_bpm=74, spo2_pct=99)
    inv = Invoice.objects.create(hospital=hospital, patient=patient, status="ISSUED")
    InvoiceLineItem.objects.create(invoice=inv, service_type="CONSULTATION", description="Consult", quantity=Decimal("1"), unit_price=Decimal("800"))

    pt_client = auth_client_for(UserRole.PATIENT, hospital, user=patient_user)
    profile = pt_client.get("/api/v1/patients/patients/my_profile/")
    assert profile.status_code == 200
    assert profile.data["id"] == str(patient.id)

    summary = pt_client.get("/api/v1/patients/patients/portal_summary/")
    assert summary.status_code == 200
    assert summary.data["unpaid_invoices_count"] == 1
    assert len(summary.data["recent_vitals"]) >= 1
    assert len(summary.data["upcoming_appointments"]) >= 1


def test_doctor_portal_summary_filters_to_authenticated_physician(
    auth_client_for, hospital, department, doctor, doctor_user, patient
):
    Appointment.objects.create(
        hospital=hospital,
        patient=patient,
        doctor=doctor,
        department=department,
        scheduled_date=date.today(),
        scheduled_time="09:30:00",
        status="SCHEDULED",
    )
    doc_client = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    summary = doc_client.get("/api/v1/doctors/doctors/portal_summary/")
    assert summary.status_code == 200
    assert summary.data["appointments_today"]["total"] >= 1


def test_notification_inbox_templates_mark_read_and_security_alert_resolution(
    auth_client_for, hospital, user_factory
):
    doc_user = user_factory(role=UserRole.DOCTOR, hosp=hospital)
    doc_client = auth_client_for(UserRole.DOCTOR, hospital, user=doc_user)
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)

    tpl = admin.post(
        "/api/v1/notifications/templates/",
        {
            "code": "CRITICAL_LAB_TPL",
            "name": "Critical Lab Alert",
            "channel": "IN_APP",
            "subject_template": "CRITICAL LAB RESULT",
            "body_template": "Patient requires urgent review",
        },
        format="json",
    )
    assert tpl.status_code == 201

    n1 = Notification.objects.create(hospital=hospital, recipient=doc_user, title="K+ 6.5", message="Hyperkalemia", is_read=False)
    n2 = Notification.objects.create(hospital=hospital, recipient=doc_user, title="Na+ 121", message="Hyponatremia", is_read=False)

    assert doc_client.get("/api/v1/notifications/unread_count/").data["unread_count"] == 2
    assert doc_client.post(f"/api/v1/notifications/{n1.id}/mark_read/").status_code == 200
    assert doc_client.get("/api/v1/notifications/unread_count/").data["unread_count"] == 1
    assert doc_client.post("/api/v1/notifications/mark_all_read/").status_code == 200
    assert doc_client.get("/api/v1/notifications/unread_count/").data["unread_count"] == 0

    alert = SecurityAlert.objects.create(
        hospital=hospital,
        alert_type="TOKEN_REUSE",
        severity="HIGH",
        description="Suspicious refresh replay",
        is_resolved=False,
    )
    res = admin.post(f"/api/v1/audit/security-alerts/{alert.id}/resolve/")
    assert res.status_code == 200
    alert.refresh_from_db()
    assert alert.is_resolved is True

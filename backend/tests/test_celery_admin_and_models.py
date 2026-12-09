"""Tests for Django Admin registrations, Model methods/str, OpenAPI schema, and all 10 Celery tasks."""
from __future__ import annotations

from datetime import date, time, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import RolePermissionPolicy, User, UserRole, UserSession
from apps.analytics.models import AIForecastRun, ReportSnapshot
from apps.analytics.tasks import generate_daily_hospital_snapshots
from apps.appointments.models import Appointment, AppointmentQueue
from apps.appointments.tasks import send_upcoming_appointment_reminders
from apps.audit.models import AuditLog, SecurityAlert
from apps.audit.tasks import detect_failed_login_bursts
from apps.billing.models import Invoice, InvoiceLineItem, Payment
from apps.billing.tasks import flag_overdue_invoices
from apps.doctors.models import Doctor, DoctorSchedule
from apps.emergency.models import EmergencyVisit, TriageAssessment
from apps.emr.models import Allergy, ClinicalNote, Diagnosis, MedicalRecord, VitalSign
from apps.hospitals.models import Department, Hospital, SystemConfiguration
from apps.hr.models import AttendanceRecord, PayrollRun, Payslip, ShiftSchedule, StaffProfile
from apps.hr.tasks import compute_daily_attendance_summary
from apps.insurance.models import InsuranceClaim, InsurancePolicy, InsuranceProvider
from apps.inventory.models import (
    InventoryItem,
    PurchaseOrder,
    PurchaseOrderItem,
    StockTransaction,
    Supplier,
)
from apps.inventory.tasks import alert_low_inventory_items
from apps.ipd.models import DischargeSummary, IPDAdmission, IPDRoundNote
from apps.ipd.tasks import notify_expected_discharges
from apps.laboratory.models import LabOrder, LabResult, LabTestCatalog
from apps.laboratory.tasks import flag_overdue_stat_lab_orders
from apps.notifications.models import Notification, NotificationTemplate
from apps.notifications.tasks import cleanup_old_read_notifications
from apps.nursing.models import MedicationAdministration, NursingCarePlan, NursingShiftHandover
from apps.opd.models import OPDVisit
from apps.patients.models import Patient, PatientDocument
from apps.pharmacy.models import (
    Medicine,
    MedicineBatch,
    PharmacyDispense,
    Prescription,
    PrescriptionItem,
)
from apps.pharmacy.tasks import scan_low_stock_and_expiring_batches
from apps.radiology.models import ImagingRecord, RadiologyOrder
from apps.surgery.models import OperationTheatre, SurgerySchedule
from apps.wards.models import Bed, BedAllocation, Ward
from config.celery import debug_task
from django.apps import apps
from django.contrib import admin
from django.utils import timezone

pytestmark = pytest.mark.django_db

ALL_DOMAIN_MODELS = [
    User,
    UserSession,
    RolePermissionPolicy,
    Hospital,
    Department,
    SystemConfiguration,
    Patient,
    PatientDocument,
    MedicalRecord,
    VitalSign,
    Allergy,
    Diagnosis,
    ClinicalNote,
    Doctor,
    DoctorSchedule,
    Appointment,
    AppointmentQueue,
    OPDVisit,
    IPDAdmission,
    IPDRoundNote,
    DischargeSummary,
    EmergencyVisit,
    TriageAssessment,
    Ward,
    Bed,
    BedAllocation,
    NursingCarePlan,
    MedicationAdministration,
    NursingShiftHandover,
    Medicine,
    MedicineBatch,
    Prescription,
    PrescriptionItem,
    PharmacyDispense,
    LabTestCatalog,
    LabOrder,
    LabResult,
    RadiologyOrder,
    ImagingRecord,
    Invoice,
    InvoiceLineItem,
    Payment,
    InsuranceProvider,
    InsurancePolicy,
    InsuranceClaim,
    Supplier,
    InventoryItem,
    PurchaseOrder,
    PurchaseOrderItem,
    StockTransaction,
    StaffProfile,
    ShiftSchedule,
    AttendanceRecord,
    PayrollRun,
    Payslip,
    OperationTheatre,
    SurgerySchedule,
    Notification,
    NotificationTemplate,
    AuditLog,
    SecurityAlert,
    ReportSnapshot,
    AIForecastRun,
]


@pytest.mark.parametrize("model_cls", ALL_DOMAIN_MODELS)
def test_model_registered_in_django_admin(model_cls):
    assert model_cls in admin.site._registry
    model_admin = admin.site._registry[model_cls]
    assert len(model_admin.list_display) >= 1


def test_total_database_tables_exceeds_target():
    medicore_models = [
        m for m in apps.get_models() if m._meta.app_label not in {"admin", "auth", "contenttypes", "sessions", "token_blacklist"}
    ]
    assert len(medicore_models) >= 55


def test_openapi_schema_and_swagger_ui_endpoints(api_client):
    schema_res = api_client.get("/api/schema/")
    assert schema_res.status_code == 200
    assert b"MediCore" in schema_res.content

    docs_res = api_client.get("/api/docs/")
    assert docs_res.status_code == 200


def test_celery_debug_task_executes():
    res = debug_task.apply()
    assert "Request:" in str(res.result)


def test_celery_pharmacy_low_stock_and_expiry_task(hospital, user_factory):
    pharmacist = user_factory(role=UserRole.PHARMACIST, hosp=hospital)
    med = Medicine.objects.create(
        hospital=hospital,
        sku="CEL-MED-1",
        name="Ceftriaxone 1g",
        generic_name="Ceftriaxone",
        unit_price=Decimal("90.00"),
        reorder_level=30,
    )
    MedicineBatch.objects.create(
        hospital=hospital,
        medicine=med,
        batch_number="CEL-B1",
        quantity_received=10,
        quantity_remaining=10,
        expiry_date=date.today() + timedelta(days=10),
        cost_price=Decimal("40.00"),
    )
    result = scan_low_stock_and_expiring_batches.apply(kwargs={"expiry_days": 30}).result
    assert result["low_stock_alerts"] >= 1
    assert result["expiry_alerts"] >= 1
    assert Notification.objects.filter(recipient=pharmacist, category="PHARMACY").count() >= 2


def test_celery_billing_flag_overdue_invoices_task(hospital, patient, user_factory):
    accountant = user_factory(role=UserRole.ACCOUNTANT, hosp=hospital)
    inv = Invoice.objects.create(
        hospital=hospital,
        patient=patient,
        total_amount=Decimal("1200.00"),
        status="ISSUED",
        due_date=date.today() - timedelta(days=3),
    )
    result = flag_overdue_invoices.apply().result
    assert result["overdue_marked"] == 1
    inv.refresh_from_db()
    assert inv.status == "OVERDUE"
    assert Notification.objects.filter(recipient=accountant, category="BILLING").exists()


def test_celery_appointment_reminders_task(hospital, department, doctor, patient, patient_user):
    tomorrow = date.today() + timedelta(days=1)
    Appointment.objects.create(
        hospital=hospital,
        patient=patient,
        doctor=doctor,
        department=department,
        scheduled_date=tomorrow,
        scheduled_time=time(10, 0),
        status="SCHEDULED",
    )
    res = send_upcoming_appointment_reminders.apply(kwargs={"days_ahead": 1}).result
    assert res["appointments_checked"] == 1
    assert res["reminders_sent"] == 1
    assert Notification.objects.filter(recipient=patient_user, category="APPOINTMENT").exists()


def test_celery_hr_daily_attendance_summary_task(hospital, department, user_factory):
    u = user_factory(role=UserRole.NURSE, hosp=hospital)
    sp = StaffProfile.objects.create(
        hospital=hospital, user=u, department=department, employee_code="CEL-EMP-1", designation="RN", join_date=date.today(), base_salary=Decimal("30000")
    )
    AttendanceRecord.objects.create(
        hospital=hospital, staff=sp, date=date.today(), status="PRESENT", hours_worked=Decimal("8.50")
    )
    res = compute_daily_attendance_summary.apply().result
    assert res["total_records"] == 1
    assert res["total_hours"] == 8.5


def test_celery_inventory_low_stock_alert_task(hospital, user_factory):
    admin = user_factory(role=UserRole.HOSPITAL_ADMIN, hosp=hospital)
    InventoryItem.objects.create(
        hospital=hospital, sku="CEL-INV-1", name="N95 Masks", current_stock=5, reorder_level=20, unit_cost=Decimal("50")
    )
    res = alert_low_inventory_items.apply().result
    assert res["low_items"] == 1
    assert res["alerts_created"] >= 1
    assert Notification.objects.filter(recipient=admin, title__icontains="CEL-INV-1").exists()


def test_celery_audit_failed_login_burst_detector_task(hospital):
    for _ in range(6):
        AuditLog.objects.create(
            hospital=hospital,
            action="AUTH_LOGIN_FAILED",
            resource_type="auth",
            ip_address="203.0.113.55",
            status_code=401,
        )
    res = detect_failed_login_bursts.apply(kwargs={"window_minutes": 15, "threshold": 5}).result
    assert res["bursts_detected"] >= 1
    assert res["alerts_created"] >= 1
    assert SecurityAlert.objects.filter(alert_type="IP_FAILED_LOGIN_BURST", source_ip="203.0.113.55").exists()


def test_celery_analytics_daily_snapshot_task(hospital, user_factory):
    user_factory(role=UserRole.HOSPITAL_ADMIN, hosp=hospital)
    res = generate_daily_hospital_snapshots.apply().result
    assert res["snapshots_created"] >= 1
    assert ReportSnapshot.objects.filter(hospital=hospital, report_type="DAILY_OPERATIONAL").exists()


def test_celery_notifications_cleanup_task(hospital, doctor_user):
    old_n = Notification.objects.create(
        hospital=hospital,
        recipient=doctor_user,
        title="Old Notice",
        message="Read long ago",
        is_read=True,
        read_at=timezone.now() - timedelta(days=120),
    )
    res = cleanup_old_read_notifications.apply(kwargs={"retention_days": 90}).result
    assert res["archived_notifications"] == 1
    old_n.refresh_from_db()
    assert old_n.is_active is False


def test_celery_lab_stat_sla_monitoring_task(hospital, patient, doctor_user, user_factory):
    lab_tech = user_factory(role=UserRole.LAB_TECH, hosp=hospital)
    cat = LabTestCatalog.objects.create(hospital=hospital, code="STAT-TROP", name="Troponin I", price=Decimal("800"))
    order = LabOrder.objects.create(hospital=hospital, patient=patient, ordered_by=doctor_user, test=cat, priority="STAT", status="ORDERED")
    LabOrder.objects.filter(pk=order.pk).update(created_at=timezone.now() - timedelta(minutes=90))
    res = flag_overdue_stat_lab_orders.apply(kwargs={"sla_minutes": 60}).result
    assert res["overdue_stat_orders"] == 1
    assert Notification.objects.filter(recipient=lab_tech, category="LAB").exists()


def test_celery_ipd_expected_discharge_notification_task(hospital, department, doctor, doctor_user, patient):
    IPDAdmission.objects.create(
        hospital=hospital,
        patient=patient,
        attending_doctor=doctor,
        department=department,
        admission_reason="Observation",
        expected_discharge_at=timezone.now() + timedelta(hours=6),
        status="STABLE",
    )
    res = notify_expected_discharges.apply().result
    assert res["due_admissions"] == 1
    assert Notification.objects.filter(recipient=doctor_user, title__icontains="Discharge Planning Due").exists()

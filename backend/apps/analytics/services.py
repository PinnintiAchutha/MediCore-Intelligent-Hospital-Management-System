"""Database aggregation services for MediCore Analytics Dashboards and CSV Exports."""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.db.models import Count, F, Q, Sum
from django.db.models.functions import TruncDate, TruncMonth
from django.utils import timezone

from apps.accounts.models import UserRole
from apps.appointments.models import Appointment
from apps.audit.models import AuditLog, SecurityAlert
from apps.billing.models import Invoice, Payment
from apps.doctors.models import Doctor
from apps.emergency.models import EmergencyVisit, TriageAssessment
from apps.hospitals.models import Department, Hospital
from apps.hr.models import AttendanceRecord, PayrollRun, ShiftSchedule, StaffProfile
from apps.insurance.models import InsuranceClaim, InsurancePolicy
from apps.inventory.models import InventoryItem, PurchaseOrder
from apps.ipd.models import DischargeSummary, IPDAdmission
from apps.laboratory.models import LabOrder, LabResult
from apps.nursing.models import MedicationAdministration, NursingCarePlan
from apps.opd.models import OPDVisit
from apps.patients.models import Patient
from apps.pharmacy.models import Medicine, MedicineBatch, Prescription
from apps.radiology.models import ImagingRecord, RadiologyOrder
from apps.surgery.models import OperationTheatre, SurgerySchedule
from apps.wards.models import Bed, Ward


def _scope_qs(qs, hospital_id: str | None, enforce_hospital: bool):
    """Apply active flag and hospital tenant filter cleanly."""
    if any(f.name == "is_active" for f in qs.model._meta.fields):
        qs = qs.filter(is_active=True)
    if hospital_id:
        return qs.filter(hospital_id=hospital_id)
    if enforce_hospital:
        return qs.none()
    return qs


def _to_float(val: Any) -> float:
    if val is None:
        return 0.0
    if isinstance(val, Decimal):
        return float(val)
    return float(val)


def _month_start(dt):
    return dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def _build_patient_dashboard(user) -> dict[str, Any]:
    """Patient-scoped personal summary without exposing hospital-wide metrics."""
    today = timezone.localdate()
    appts_qs = Appointment.objects.filter(is_active=True, patient__user=user)
    rx_qs = Prescription.objects.filter(is_active=True, patient__user=user)
    lab_qs = LabOrder.objects.filter(is_active=True, patient__user=user)
    inv_qs = Invoice.objects.filter(is_active=True, patient__user=user)

    upcoming_appts = appts_qs.filter(
        scheduled_date__gte=today,
        status__in=["SCHEDULED", "CHECKED_IN"],
    ).count()
    active_rx = rx_qs.filter(status__in=["PENDING", "PARTIALLY_DISPENSED"]).count()
    pending_labs = lab_qs.exclude(status__in=["COMPLETED", "VERIFIED", "CANCELLED"]).count()
    inv_totals = inv_qs.aggregate(
        billed=Sum("total_amount"),
        paid=Sum("paid_amount"),
    )
    balance_due = max(0.0, _to_float(inv_totals["billed"]) - _to_float(inv_totals["paid"]))

    appt_status_rows = list(
        appts_qs.values("status").annotate(count=Count("id")).order_by("status")
    )

    return {
        "role": user.role,
        "scope": "patient",
        "hospital_id": str(user.hospital_id) if user.hospital_id else None,
        "generated_at": timezone.now().isoformat(),
        "kpi_cards": [
            {"key": "upcoming_appointments", "label": "Upcoming Appointments", "value": upcoming_appts, "unit": "count", "category": "appointments"},
            {"key": "active_prescriptions", "label": "Active Prescriptions", "value": active_rx, "unit": "count", "category": "pharmacy"},
            {"key": "pending_lab_orders", "label": "Pending Lab Tests", "value": pending_labs, "unit": "count", "category": "laboratory"},
            {"key": "balance_due", "label": "Outstanding Balance", "value": round(balance_due, 2), "unit": "currency", "category": "billing"},
        ],
        "summary": {
            "appointments": {"upcoming": upcoming_appts, "total": appts_qs.count()},
            "pharmacy": {"active_prescriptions": active_rx, "total": rx_qs.count()},
            "laboratory": {"pending": pending_labs, "total": lab_qs.count()},
            "billing": {"balance_due": round(balance_due, 2)},
        },
        "admissions_trend": [],
        "department_workload": [],
        "revenue_vs_collections": [],
        "bed_occupancy_by_ward": [],
        "appointment_status_breakdown": [
            {"status": row["status"], "count": row["count"]} for row in appt_status_rows
        ],
    }


def build_dashboard_payload(user, requested_hospital_id: str | None = None) -> dict[str, Any]:
    """Build role-aware executive, clinical, financial, and operational analytics."""
    if getattr(user, "role", None) == UserRole.PATIENT and not user.is_superuser:
        return _build_patient_dashboard(user)

    is_super = bool(getattr(user, "is_superuser", False) or getattr(user, "role", None) == UserRole.SUPER_ADMIN)
    if is_super:
        hospital_id = requested_hospital_id or None
        enforce_hospital = False
        scope = "hospital" if hospital_id else "global"
    else:
        hospital_id = str(user.hospital_id) if user.hospital_id else None
        enforce_hospital = True
        scope = "hospital"

    today = timezone.localdate()
    now = timezone.now()
    trend_start = now - timedelta(days=13)
    trend_start_date = trend_start.date()

    # Core scoped querysets
    hospitals_qs = Hospital.objects.filter(is_active=True)
    if hospital_id:
        hospitals_qs = hospitals_qs.filter(id=hospital_id)
    departments_qs = _scope_qs(Department.objects.all(), hospital_id, enforce_hospital)
    patients_qs = _scope_qs(Patient.objects.all(), hospital_id, enforce_hospital)
    doctors_qs = _scope_qs(Doctor.objects.all(), hospital_id, enforce_hospital)
    appts_qs = _scope_qs(Appointment.objects.all(), hospital_id, enforce_hospital)
    opd_qs = _scope_qs(OPDVisit.objects.all(), hospital_id, enforce_hospital)
    ipd_qs = _scope_qs(IPDAdmission.objects.all(), hospital_id, enforce_hospital)
    discharge_qs = _scope_qs(DischargeSummary.objects.all(), hospital_id, enforce_hospital)
    er_qs = _scope_qs(EmergencyVisit.objects.all(), hospital_id, enforce_hospital)
    triage_qs = _scope_qs(TriageAssessment.objects.all(), hospital_id, enforce_hospital)
    wards_qs = _scope_qs(Ward.objects.all(), hospital_id, enforce_hospital)
    beds_qs = _scope_qs(Bed.objects.all(), hospital_id, enforce_hospital)
    care_plans_qs = _scope_qs(NursingCarePlan.objects.all(), hospital_id, enforce_hospital)
    mar_qs = _scope_qs(MedicationAdministration.objects.all(), hospital_id, enforce_hospital)
    meds_qs = _scope_qs(Medicine.objects.all(), hospital_id, enforce_hospital)
    batches_qs = _scope_qs(MedicineBatch.objects.all(), hospital_id, enforce_hospital)
    rx_qs = _scope_qs(Prescription.objects.all(), hospital_id, enforce_hospital)
    lab_orders_qs = _scope_qs(LabOrder.objects.all(), hospital_id, enforce_hospital)
    lab_results_qs = _scope_qs(LabResult.objects.all(), hospital_id, enforce_hospital)
    rad_orders_qs = _scope_qs(RadiologyOrder.objects.all(), hospital_id, enforce_hospital)
    imaging_qs = _scope_qs(ImagingRecord.objects.all(), hospital_id, enforce_hospital)
    invoices_qs = _scope_qs(Invoice.objects.all(), hospital_id, enforce_hospital)
    payments_qs = _scope_qs(Payment.objects.all(), hospital_id, enforce_hospital)
    policies_qs = _scope_qs(InsurancePolicy.objects.all(), hospital_id, enforce_hospital)
    claims_qs = _scope_qs(InsuranceClaim.objects.all(), hospital_id, enforce_hospital)
    inv_items_qs = _scope_qs(InventoryItem.objects.all(), hospital_id, enforce_hospital)
    po_qs = _scope_qs(PurchaseOrder.objects.all(), hospital_id, enforce_hospital)
    staff_qs = _scope_qs(StaffProfile.objects.all(), hospital_id, enforce_hospital)
    shifts_qs = _scope_qs(ShiftSchedule.objects.all(), hospital_id, enforce_hospital)
    attendance_qs = _scope_qs(AttendanceRecord.objects.all(), hospital_id, enforce_hospital)
    payroll_qs = _scope_qs(PayrollRun.objects.all(), hospital_id, enforce_hospital)
    ot_qs = _scope_qs(OperationTheatre.objects.all(), hospital_id, enforce_hospital)
    surgeries_qs = _scope_qs(SurgerySchedule.objects.all(), hospital_id, enforce_hospital)
    audit_qs = _scope_qs(AuditLog.objects.all(), hospital_id, enforce_hospital)
    alerts_qs = _scope_qs(SecurityAlert.objects.all(), hospital_id, enforce_hospital)

    # Aggregations
    total_beds = beds_qs.count()
    occupied_beds = beds_qs.filter(status=Bed.Status.OCCUPIED).count()
    available_beds = beds_qs.filter(status=Bed.Status.AVAILABLE).count()
    bed_occupancy_pct = round((occupied_beds / total_beds) * 100, 1) if total_beds else 0.0

    active_ipd = ipd_qs.exclude(status="DISCHARGED").count()
    critical_ipd = ipd_qs.filter(status="CRITICAL").count()
    active_er = er_qs.exclude(status__in=["DISCHARGED", "TRANSFERRED"]).count()
    today_appts = appts_qs.filter(scheduled_date=today).count()
    today_opd = opd_qs.filter(created_at__date=today).count()
    pending_rx = rx_qs.filter(status__in=["PENDING", "PARTIALLY_DISPENSED"]).count()
    low_stock_meds = meds_qs.filter(current_stock__lte=F("reorder_level")).count()
    expiring_batches = batches_qs.filter(
        expiry_date__lte=today + timedelta(days=30),
        quantity_remaining__gt=0,
    ).count()

    pending_labs = lab_orders_qs.exclude(status__in=["COMPLETED", "VERIFIED", "CANCELLED"]).count()
    abnormal_labs = lab_results_qs.filter(is_abnormal=True).count()
    pending_rads = rad_orders_qs.exclude(status__in=["COMPLETED", "REPORTED", "CANCELLED"]).count()
    critical_rads = imaging_qs.filter(is_critical=True).count()

    inv_agg = invoices_qs.exclude(status="CANCELLED").aggregate(
        total_billed=Sum("total_amount"),
        total_paid=Sum("paid_amount"),
    )
    total_billed = _to_float(inv_agg["total_billed"])
    total_collected = _to_float(
        payments_qs.filter(status="COMPLETED").aggregate(total=Sum("amount"))["total"]
    )
    outstanding_ar = max(0.0, total_billed - _to_float(inv_agg["total_paid"]))

    claims_agg = claims_qs.aggregate(
        claimed=Sum("claimed_amount"),
        approved=Sum("approved_amount"),
    )
    pending_claims = claims_qs.filter(status__in=["DRAFT", "SUBMITTED", "UNDER_REVIEW"]).count()

    low_stock_inv = inv_items_qs.filter(current_stock__lte=F("reorder_level")).count()
    open_pos = po_qs.filter(status__in=["DRAFT", "SUBMITTED", "APPROVED"]).count()

    total_staff = staff_qs.count()
    today_present = attendance_qs.filter(date=today, status__in=["PRESENT", "LATE", "HALF_DAY"]).count()
    today_shifts = shifts_qs.filter(shift_date=today).count()
    latest_payroll = payroll_qs.order_by("-payroll_year", "-payroll_month").first()

    scheduled_surgeries = surgeries_qs.filter(
        status__in=["SCHEDULED", "PRE_OP", "IN_PROGRESS"]
    ).count()
    available_ots = ot_qs.filter(status=OperationTheatre.Status.AVAILABLE).count()
    unresolved_alerts = alerts_qs.filter(is_resolved=False).count()

    # 1. Recharts: admissions_trend (last 14 days)
    ipd_by_day = {
        row["day"]: row["cnt"]
        for row in ipd_qs.filter(admitted_at__date__gte=trend_start_date)
        .annotate(day=TruncDate("admitted_at"))
        .values("day")
        .annotate(cnt=Count("id"))
    }
    opd_by_day = {
        row["day"]: row["cnt"]
        for row in opd_qs.filter(created_at__date__gte=trend_start_date)
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(cnt=Count("id"))
    }
    er_by_day = {
        row["day"]: row["cnt"]
        for row in er_qs.filter(arrival_time__date__gte=trend_start_date)
        .annotate(day=TruncDate("arrival_time"))
        .values("day")
        .annotate(cnt=Count("id"))
    }
    discharges_by_day = {
        row["day"]: row["cnt"]
        for row in discharge_qs.filter(discharge_datetime__date__gte=trend_start_date)
        .annotate(day=TruncDate("discharge_datetime"))
        .values("day")
        .annotate(cnt=Count("id"))
    }
    admissions_trend = []
    for offset in range(14):
        d = trend_start_date + timedelta(days=offset)
        admissions_trend.append(
            {
                "date": d.isoformat(),
                "label": d.strftime("%b %d"),
                "ipd_admissions": ipd_by_day.get(d, 0),
                "opd_visits": opd_by_day.get(d, 0),
                "er_visits": er_by_day.get(d, 0),
                "discharges": discharges_by_day.get(d, 0),
            }
        )

    # 2. Recharts: department_workload
    dept_rows = (
        departments_qs.annotate(
            appt_count=Count("appointments", filter=Q(appointments__is_active=True), distinct=True),
            opd_count=Count("opd_visits", filter=Q(opd_visits__is_active=True), distinct=True),
            ipd_count=Count("ipd_admissions", filter=Q(ipd_admissions__is_active=True), distinct=True),
        )
        .values("name", "code", "appt_count", "opd_count", "ipd_count")
        .order_by("name")[:12]
    )
    department_workload = [
        {
            "department": row["name"],
            "department_code": row["code"],
            "appointments": row["appt_count"],
            "opd_visits": row["opd_count"],
            "ipd_admissions": row["ipd_count"],
            "total_encounters": row["appt_count"] + row["opd_count"] + row["ipd_count"],
        }
        for row in dept_rows
    ]

    # 3. Recharts: revenue_vs_collections (last 6 months)
    month_starts = []
    cur_m = _month_start(now)
    for _ in range(6):
        month_starts.append(cur_m)
        prev_day = cur_m - timedelta(days=1)
        cur_m = _month_start(prev_day)
    month_starts.reverse()
    earliest_month = month_starts[0]

    billed_by_month = {
        row["m"].strftime("%Y-%m"): _to_float(row["total"])
        for row in invoices_qs.filter(created_at__gte=earliest_month)
        .exclude(status="CANCELLED")
        .annotate(m=TruncMonth("created_at"))
        .values("m")
        .annotate(total=Sum("total_amount"))
        if row["m"] is not None
    }
    collected_by_month = {
        row["m"].strftime("%Y-%m"): _to_float(row["total"])
        for row in payments_qs.filter(paid_at__gte=earliest_month, status="COMPLETED")
        .annotate(m=TruncMonth("paid_at"))
        .values("m")
        .annotate(total=Sum("amount"))
        if row["m"] is not None
    }
    revenue_vs_collections = []
    for m_dt in month_starts:
        ym = m_dt.strftime("%Y-%m")
        b_val = round(billed_by_month.get(ym, 0.0), 2)
        c_val = round(collected_by_month.get(ym, 0.0), 2)
        revenue_vs_collections.append(
            {
                "period": m_dt.strftime("%b %Y"),
                "month_key": ym,
                "billed": b_val,
                "collected": c_val,
                "pending": round(max(0.0, b_val - c_val), 2),
            }
        )

    # 4. Recharts: bed_occupancy_by_ward
    ward_rows = (
        wards_qs.annotate(
            bed_total=Count("beds", filter=Q(beds__is_active=True)),
            bed_occupied=Count("beds", filter=Q(beds__is_active=True, beds__status=Bed.Status.OCCUPIED)),
            bed_available=Count("beds", filter=Q(beds__is_active=True, beds__status=Bed.Status.AVAILABLE)),
            bed_maintenance=Count(
                "beds",
                filter=Q(beds__is_active=True, beds__status__in=[Bed.Status.MAINTENANCE, Bed.Status.CLEANING]),
            ),
        )
        .values("name", "code", "ward_type", "bed_total", "bed_occupied", "bed_available", "bed_maintenance")
        .order_by("name")
    )
    bed_occupancy_by_ward = [
        {
            "ward": row["name"],
            "ward_code": row["code"],
            "ward_type": row["ward_type"],
            "total_beds": row["bed_total"],
            "occupied_beds": row["bed_occupied"],
            "available_beds": row["bed_available"],
            "maintenance_beds": row["bed_maintenance"],
            "occupancy_rate": round((row["bed_occupied"] / row["bed_total"]) * 100, 1) if row["bed_total"] else 0.0,
        }
        for row in ward_rows
    ]

    # 5. Recharts: appointment_status_breakdown
    appt_status_map = {
        row["status"]: row["cnt"]
        for row in appts_qs.values("status").annotate(cnt=Count("id"))
    }
    appointment_status_breakdown = [
        {"status": st, "label": label, "count": appt_status_map.get(st, 0)}
        for st, label in Appointment.STATUS_CHOICES
    ]

    # Domain summaries
    role = getattr(user, "role", UserRole.HOSPITAL_ADMIN)
    clinical_summary = {
        "patients_total": patients_qs.count(),
        "doctors_total": doctors_qs.count(),
        "doctors_available": doctors_qs.filter(availability_status="AVAILABLE").count(),
        "appointments_total": appts_qs.count(),
        "appointments_today": today_appts,
        "opd_visits_total": opd_qs.count(),
        "opd_visits_today": today_opd,
        "ipd_active": active_ipd,
        "ipd_critical": critical_ipd,
        "er_active": active_er,
        "er_esi_1_2": triage_qs.filter(esi_level__in=[1, 2]).count(),
        "active_care_plans": care_plans_qs.filter(status="ACTIVE").count(),
        "scheduled_mar_doses": mar_qs.filter(status="SCHEDULED").count(),
        "surgeries_scheduled": scheduled_surgeries,
        "operation_theatres_available": available_ots,
        "operation_theatres_total": ot_qs.count(),
    }
    diagnostics_pharmacy_summary = {
        "medicines_catalog": meds_qs.count(),
        "medicines_low_stock": low_stock_meds,
        "expiring_batches_30d": expiring_batches,
        "prescriptions_pending": pending_rx,
        "prescriptions_total": rx_qs.count(),
        "lab_orders_pending": pending_labs,
        "lab_orders_total": lab_orders_qs.count(),
        "lab_results_abnormal": abnormal_labs,
        "radiology_orders_pending": pending_rads,
        "radiology_critical_findings": critical_rads,
    }
    operations_summary = {
        "hospitals_total": hospitals_qs.count(),
        "departments_total": departments_qs.count(),
        "wards_total": wards_qs.count(),
        "beds_total": total_beds,
        "beds_occupied": occupied_beds,
        "beds_available": available_beds,
        "bed_occupancy_rate": bed_occupancy_pct,
        "inventory_items_total": inv_items_qs.count(),
        "inventory_low_stock": low_stock_inv,
        "open_purchase_orders": open_pos,
    }
    financial_summary = {
        "invoices_total": invoices_qs.count(),
        "total_billed": round(total_billed, 2),
        "total_collected": round(total_collected, 2),
        "outstanding_receivables": round(outstanding_ar, 2),
        "overdue_invoices": invoices_qs.filter(status="OVERDUE").count(),
        "active_insurance_policies": policies_qs.filter(status="ACTIVE").count(),
        "insurance_claims_pending": pending_claims,
        "insurance_claimed_amount": round(_to_float(claims_agg["claimed"]), 2),
        "insurance_approved_amount": round(_to_float(claims_agg["approved"]), 2),
    }
    hr_summary = {
        "staff_total": total_staff,
        "attendance_present_today": today_present,
        "shifts_scheduled_today": today_shifts,
        "latest_payroll_net": round(_to_float(latest_payroll.total_net), 2) if latest_payroll else 0.0,
        "latest_payroll_status": latest_payroll.status if latest_payroll else None,
    }
    security_summary = {
        "audit_events_24h": audit_qs.filter(timestamp__gte=now - timedelta(hours=24)).count(),
        "unresolved_security_alerts": unresolved_alerts,
        "critical_security_alerts": alerts_qs.filter(is_resolved=False, severity="CRITICAL").count(),
    }

    # Role-tailored summary & KPI cards
    summary: dict[str, Any] = {"operations": operations_summary}
    if role in {UserRole.SUPER_ADMIN, UserRole.HOSPITAL_ADMIN} or user.is_superuser:
        summary.update(
            {
                "clinical": clinical_summary,
                "diagnostics_pharmacy": diagnostics_pharmacy_summary,
                "financial": financial_summary,
                "hr": hr_summary,
                "security": security_summary,
            }
        )
        kpi_cards = [
            {"key": "total_patients", "label": "Registered Patients", "value": clinical_summary["patients_total"], "unit": "count", "category": "clinical"},
            {"key": "bed_occupancy_rate", "label": "Bed Occupancy Rate", "value": bed_occupancy_pct, "unit": "percent", "category": "operations"},
            {"key": "active_ipd", "label": "Active IPD Admissions", "value": active_ipd, "unit": "count", "category": "clinical"},
            {"key": "today_appointments", "label": "Today's Appointments", "value": today_appts, "unit": "count", "category": "appointments"},
            {"key": "total_collected", "label": "Total Revenue Collected", "value": round(total_collected, 2), "unit": "currency", "category": "financial"},
            {"key": "outstanding_ar", "label": "Outstanding Receivables", "value": round(outstanding_ar, 2), "unit": "currency", "category": "financial"},
            {"key": "pending_diagnostics", "label": "Pending Lab & Radiology", "value": pending_labs + pending_rads, "unit": "count", "category": "diagnostics"},
            {"key": "security_alerts", "label": "Open Security Alerts", "value": unresolved_alerts, "unit": "count", "category": "security"},
        ]
    elif role in {UserRole.DOCTOR, UserRole.NURSE}:
        summary.update({"clinical": clinical_summary, "diagnostics_pharmacy": diagnostics_pharmacy_summary})
        kpi_cards = [
            {"key": "today_appointments", "label": "Today's Appointments", "value": today_appts, "unit": "count", "category": "appointments"},
            {"key": "active_ipd", "label": "Active Inpatients", "value": active_ipd, "unit": "count", "category": "clinical"},
            {"key": "active_er", "label": "Active ER Cases", "value": active_er, "unit": "count", "category": "emergency"},
            {"key": "bed_occupancy_rate", "label": "Bed Occupancy Rate", "value": bed_occupancy_pct, "unit": "percent", "category": "operations"},
            {"key": "pending_labs", "label": "Pending Lab Orders", "value": pending_labs, "unit": "count", "category": "laboratory"},
            {"key": "scheduled_surgeries", "label": "Scheduled Surgeries", "value": scheduled_surgeries, "unit": "count", "category": "surgery"},
        ]
    elif role == UserRole.ACCOUNTANT:
        summary.update({"financial": financial_summary})
        kpi_cards = [
            {"key": "total_billed", "label": "Total Billed", "value": round(total_billed, 2), "unit": "currency", "category": "financial"},
            {"key": "total_collected", "label": "Total Collected", "value": round(total_collected, 2), "unit": "currency", "category": "financial"},
            {"key": "outstanding_ar", "label": "Outstanding Receivables", "value": round(outstanding_ar, 2), "unit": "currency", "category": "financial"},
            {"key": "pending_claims", "label": "Pending Insurance Claims", "value": pending_claims, "unit": "count", "category": "insurance"},
        ]
    elif role == UserRole.PHARMACIST:
        summary.update({"diagnostics_pharmacy": diagnostics_pharmacy_summary})
        kpi_cards = [
            {"key": "pending_rx", "label": "Pending Prescriptions", "value": pending_rx, "unit": "count", "category": "pharmacy"},
            {"key": "low_stock_meds", "label": "Low Stock Medicines", "value": low_stock_meds, "unit": "count", "category": "pharmacy"},
            {"key": "expiring_batches", "label": "Batches Expiring (30d)", "value": expiring_batches, "unit": "count", "category": "pharmacy"},
            {"key": "low_stock_inv", "label": "Low Stock Inventory", "value": low_stock_inv, "unit": "count", "category": "inventory"},
        ]
    elif role == UserRole.LAB_TECH:
        summary.update({"diagnostics_pharmacy": diagnostics_pharmacy_summary})
        kpi_cards = [
            {"key": "pending_labs", "label": "Pending Lab Orders", "value": pending_labs, "unit": "count", "category": "laboratory"},
            {"key": "abnormal_labs", "label": "Abnormal Results", "value": abnormal_labs, "unit": "count", "category": "laboratory"},
            {"key": "pending_rads", "label": "Pending Radiology Studies", "value": pending_rads, "unit": "count", "category": "radiology"},
            {"key": "critical_rads", "label": "Critical Imaging Alerts", "value": critical_rads, "unit": "count", "category": "radiology"},
        ]
    elif role == UserRole.HR_MANAGER:
        summary.update({"hr": hr_summary})
        kpi_cards = [
            {"key": "staff_total", "label": "Total Active Staff", "value": total_staff, "unit": "count", "category": "hr"},
            {"key": "today_present", "label": "Present Today", "value": today_present, "unit": "count", "category": "hr"},
            {"key": "today_shifts", "label": "Shifts Today", "value": today_shifts, "unit": "count", "category": "hr"},
            {"key": "latest_payroll", "label": "Latest Payroll Net", "value": hr_summary["latest_payroll_net"], "unit": "currency", "category": "hr"},
        ]
    else:  # Receptionist and other front-desk staff
        summary.update({"clinical": clinical_summary})
        kpi_cards = [
            {"key": "today_appointments", "label": "Today's Appointments", "value": today_appts, "unit": "count", "category": "appointments"},
            {"key": "today_opd", "label": "Today's OPD Visits", "value": today_opd, "unit": "count", "category": "opd"},
            {"key": "available_beds", "label": "Available Beds", "value": available_beds, "unit": "count", "category": "wards"},
            {"key": "active_er", "label": "Active ER Visits", "value": active_er, "unit": "count", "category": "emergency"},
        ]

    # Hide financial chart for purely clinical/HR/lab roles if appropriate, or keep clean 0/empty
    include_financial_chart = (
        is_super or role in {UserRole.HOSPITAL_ADMIN, UserRole.ACCOUNTANT}
    )

    return {
        "role": role,
        "scope": scope,
        "hospital_id": hospital_id,
        "generated_at": now.isoformat(),
        "kpi_cards": kpi_cards,
        "summary": summary,
        "admissions_trend": admissions_trend,
        "department_workload": department_workload,
        "revenue_vs_collections": revenue_vs_collections if include_financial_chart else [],
        "bed_occupancy_by_ward": bed_occupancy_by_ward,
        "appointment_status_breakdown": appointment_status_breakdown,
    }


def build_csv_export(report_type: str, hospital_id: str | None, enforce_hospital: bool) -> tuple[list[str], list[list[Any]]]:
    """Return CSV header and rows from actual database records for the requested report_type."""
    if report_type == "financial":
        headers = [
            "Invoice Number",
            "Hospital",
            "Patient MRN",
            "Patient Name",
            "Encounter Type",
            "Status",
            "Subtotal",
            "Discount",
            "Tax",
            "Total Amount",
            "Paid Amount",
            "Balance Due",
            "Due Date",
            "Created At",
        ]
        qs = _scope_qs(
            Invoice.objects.select_related("hospital", "patient").all(),
            hospital_id,
            enforce_hospital,
        ).order_by("-created_at")
        rows = [
            [
                inv.invoice_number,
                inv.hospital.code if inv.hospital else "",
                inv.patient.mrn if inv.patient else "",
                inv.patient.full_name if inv.patient else "",
                inv.encounter_type,
                inv.status,
                f"{inv.subtotal:.2f}",
                f"{inv.discount_amount:.2f}",
                f"{inv.tax_amount:.2f}",
                f"{inv.total_amount:.2f}",
                f"{inv.paid_amount:.2f}",
                f"{inv.balance_due:.2f}",
                inv.due_date.isoformat() if inv.due_date else "",
                inv.created_at.isoformat(),
            ]
            for inv in qs
        ]
        return headers, rows

    if report_type == "clinical":
        headers = [
            "Encounter Type",
            "Reference Number",
            "Hospital",
            "Patient MRN",
            "Patient Name",
            "Department",
            "Clinician",
            "Status",
            "Clinical Summary",
            "Timestamp",
        ]
        rows: list[list[Any]] = []
        ipd_qs = _scope_qs(
            IPDAdmission.objects.select_related(
                "hospital", "patient", "department", "attending_doctor__user"
            ).all(),
            hospital_id,
            enforce_hospital,
        )
        for adm in ipd_qs:
            doc_name = adm.attending_doctor.user.get_full_name() if adm.attending_doctor_id else ""
            rows.append(
                [
                    "IPD",
                    adm.admission_number,
                    adm.hospital.code,
                    adm.patient.mrn,
                    adm.patient.full_name,
                    adm.department.name if adm.department_id else "",
                    doc_name,
                    adm.status,
                    adm.admission_reason,
                    adm.admitted_at.isoformat(),
                ]
            )
        opd_qs = _scope_qs(
            OPDVisit.objects.select_related(
                "hospital", "patient", "department", "doctor__user"
            ).all(),
            hospital_id,
            enforce_hospital,
        )
        for visit in opd_qs:
            doc_name = visit.doctor.user.get_full_name() if visit.doctor_id else ""
            rows.append(
                [
                    "OPD",
                    visit.visit_number,
                    visit.hospital.code,
                    visit.patient.mrn,
                    visit.patient.full_name,
                    visit.department.name if visit.department_id else "",
                    doc_name,
                    visit.status,
                    visit.chief_complaint,
                    visit.created_at.isoformat(),
                ]
            )
        er_qs = _scope_qs(
            EmergencyVisit.objects.select_related(
                "hospital", "patient", "assigned_doctor__user"
            ).all(),
            hospital_id,
            enforce_hospital,
        )
        for er in er_qs:
            doc_name = er.assigned_doctor.user.get_full_name() if er.assigned_doctor_id else ""
            patient_mrn = er.patient.mrn if er.patient_id else "TEMP"
            patient_name = er.patient.full_name if er.patient_id else er.temporary_name
            rows.append(
                [
                    "EMERGENCY",
                    er.er_number,
                    er.hospital.code,
                    patient_mrn,
                    patient_name,
                    "Emergency",
                    doc_name,
                    er.status,
                    er.chief_complaint,
                    er.arrival_time.isoformat(),
                ]
            )
        return headers, rows

    if report_type == "inventory":
        headers = [
            "Catalog Type",
            "Hospital",
            "SKU",
            "Name",
            "Category",
            "Unit / Dosage Form",
            "Current Stock",
            "Reorder Level",
            "Low Stock",
            "Unit Cost / Price",
            "Location / Manufacturer",
        ]
        rows = []
        inv_qs = _scope_qs(
            InventoryItem.objects.select_related("hospital").all(),
            hospital_id,
            enforce_hospital,
        )
        for item in inv_qs:
            rows.append(
                [
                    "INVENTORY",
                    item.hospital.code,
                    item.sku,
                    item.name,
                    item.category,
                    item.unit,
                    f"{item.current_stock:.2f}",
                    f"{item.reorder_level:.2f}",
                    "YES" if item.is_low_stock else "NO",
                    f"{item.unit_cost:.2f}",
                    item.location,
                ]
            )
        med_qs = _scope_qs(
            Medicine.objects.select_related("hospital").all(),
            hospital_id,
            enforce_hospital,
        )
        for med in med_qs:
            rows.append(
                [
                    "PHARMACY",
                    med.hospital.code,
                    med.sku,
                    med.name,
                    med.category,
                    med.dosage_form,
                    str(med.current_stock),
                    str(med.reorder_level),
                    "YES" if med.current_stock <= med.reorder_level else "NO",
                    f"{med.unit_price:.2f}",
                    med.manufacturer,
                ]
            )
        return headers, rows

    raise ValueError(f"Unsupported report_type: {report_type}")

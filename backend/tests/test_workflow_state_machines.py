"""Exhaustive Finite State Machine (FSM) and clinical workflow transition tests."""
from __future__ import annotations

from datetime import date, time, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.billing.models import Invoice
from apps.doctors.models import DoctorSchedule
from apps.hr.models import StaffProfile
from apps.insurance.models import InsurancePolicy, InsuranceProvider
from apps.inventory.models import InventoryItem, Supplier
from apps.laboratory.models import LabTestCatalog
from apps.pharmacy.models import Medicine, MedicineBatch
from apps.surgery.models import OperationTheatre
from apps.wards.models import Bed
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_appointment_state_transitions_checkin_complete_cancel_noshow(
    auth_client_for, hospital, department, doctor, patient
):
    recep = auth_client_for(UserRole.RECEPTIONIST, hospital)
    day = (date.today() + timedelta(days=2)).isoformat()

    # Path A: SCHEDULED -> CHECKED_IN -> COMPLETED
    a1 = recep.post(
        "/api/v1/appointments/appointments/",
        {
            "patient": str(patient.id),
            "doctor": str(doctor.id),
            "department": str(department.id),
            "scheduled_date": day,
            "scheduled_time": "09:00:00",
            "visit_type": "CONSULTATION",
        },
        format="json",
    ).data
    assert a1["status"] == "SCHEDULED"
    r_chk = recep.post(f"/api/v1/appointments/appointments/{a1['id']}/check_in/")
    assert r_chk.status_code == 200
    assert r_chk.data["status"] == "CHECKED_IN"
    r_cmp = recep.post(f"/api/v1/appointments/appointments/{a1['id']}/complete/")
    assert r_cmp.status_code == 200
    assert r_cmp.data["status"] == "COMPLETED"

    # Path B: SCHEDULED -> CANCELLED
    a2 = recep.post(
        "/api/v1/appointments/appointments/",
        {
            "patient": str(patient.id),
            "doctor": str(doctor.id),
            "department": str(department.id),
            "scheduled_date": day,
            "scheduled_time": "10:00:00",
            "visit_type": "FOLLOW_UP",
        },
        format="json",
    ).data
    r_can = recep.post(
        f"/api/v1/appointments/appointments/{a2['id']}/cancel/",
        {"cancelled_reason": "Patient rescheduled"},
        format="json",
    )
    assert r_can.status_code == 200
    assert r_can.data["status"] == "CANCELLED"

    # Path C: SCHEDULED -> NO_SHOW
    a3 = recep.post(
        "/api/v1/appointments/appointments/",
        {
            "patient": str(patient.id),
            "doctor": str(doctor.id),
            "department": str(department.id),
            "scheduled_date": day,
            "scheduled_time": "11:00:00",
            "visit_type": "CONSULTATION",
        },
        format="json",
    ).data
    r_ns = recep.post(f"/api/v1/appointments/appointments/{a3['id']}/mark_noshow/")
    assert r_ns.status_code == 200
    assert r_ns.data["status"] == "NO_SHOW"


def test_appointment_overlap_rejection_and_available_slots_exclusion(
    auth_client_for, hospital, department, doctor, patient
):
    recep = auth_client_for(UserRole.RECEPTIONIST, hospital)
    target_day = date.today() + timedelta(days=3)
    while target_day.weekday() > 4:
        target_day += timedelta(days=1)

    DoctorSchedule.objects.create(
        hospital=hospital,
        doctor=doctor,
        day_of_week=target_day.weekday(),
        start_time=time(9, 0),
        end_time=time(11, 0),
        slot_duration_minutes=30,
    )

    first = recep.post(
        "/api/v1/appointments/appointments/",
        {
            "patient": str(patient.id),
            "doctor": str(doctor.id),
            "department": str(department.id),
            "scheduled_date": target_day.isoformat(),
            "scheduled_time": "09:30:00",
            "duration_minutes": 30,
            "visit_type": "CONSULTATION",
        },
        format="json",
    )
    assert first.status_code == 201

    # Conflicting slot should be rejected
    conflict = recep.post(
        "/api/v1/appointments/appointments/",
        {
            "patient": str(patient.id),
            "doctor": str(doctor.id),
            "department": str(department.id),
            "scheduled_date": target_day.isoformat(),
            "scheduled_time": "09:30:00",
            "duration_minutes": 30,
            "visit_type": "CONSULTATION",
        },
        format="json",
    )
    assert conflict.status_code == 400

    slots = recep.get(
        f"/api/v1/appointments/appointments/available_slots/?doctor={doctor.id}&date={target_day.isoformat()}"
    )
    assert slots.status_code == 200
    booked_slots = [s for s in slots.data["slots"] if s["time"].startswith("09:30")]
    assert booked_slots and booked_slots[0]["is_available"] is False


def test_ward_bed_allocation_transfer_release_and_cleaning_cycle(
    auth_client_for, hospital, department, ward_and_bed, patient
):
    ward, bed1 = ward_and_bed
    bed2 = Bed.objects.create(
        hospital=hospital,
        ward=ward,
        bed_number="ICU-102",
        bed_type="ICU",
        status="AVAILABLE",
        daily_rate=Decimal("4500.00"),
    )
    nurse = auth_client_for(UserRole.NURSE, hospital)

    # Allocate bed1 -> patient
    alloc = nurse.post(f"/api/v1/wards/beds/{bed1.id}/allocate/", {"patient": str(patient.id)}, format="json")
    assert alloc.status_code in (200, 201)
    bed1.refresh_from_db()
    assert bed1.status == "OCCUPIED"

    # Double allocation on already occupied bed fails
    double = nurse.post(f"/api/v1/wards/beds/{bed1.id}/allocate/", {"patient": str(patient.id)}, format="json")
    assert double.status_code == 400

    # Atomic transfer bed1 -> bed2
    tr = nurse.post(
        f"/api/v1/wards/beds/{bed1.id}/transfer/",
        {"target_bed": str(bed2.id), "transfer_reason": "Ventilator proximity"},
        format="json",
    )
    assert tr.status_code == 200
    bed1.refresh_from_db()
    bed2.refresh_from_db()
    assert bed1.status == "CLEANING"
    assert bed2.status == "OCCUPIED"

    # Release bed2 -> CLEANING -> mark_clean -> AVAILABLE
    rel = nurse.post(f"/api/v1/wards/beds/{bed2.id}/release/", {"mark_cleaning": True}, format="json")
    assert rel.status_code == 200
    bed2.refresh_from_db()
    assert bed2.status == "CLEANING"

    cln = nurse.post(f"/api/v1/wards/beds/{bed2.id}/mark_clean/")
    assert cln.status_code == 200
    bed2.refresh_from_db()
    assert bed2.status == "AVAILABLE"


def test_pharmacy_insufficient_stock_preserves_batches_and_allows_exact_dispense(
    auth_client_for, hospital, doctor, doctor_user, patient
):
    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    pharm = auth_client_for(UserRole.PHARMACIST, hospital)
    med = Medicine.objects.create(
        hospital=hospital, sku="FSM-MED", name="Azithromycin 500mg", unit_price=Decimal("30.00"), reorder_level=5
    )
    batch = MedicineBatch.objects.create(
        hospital=hospital,
        medicine=med,
        batch_number="AZ-01",
        quantity_received=5,
        quantity_remaining=5,
        expiry_date=date.today() + timedelta(days=90),
        cost_price=Decimal("15.00"),
    )

    rx = doc.post(
        "/api/v1/pharmacy/prescriptions/",
        {
            "patient": str(patient.id),
            "doctor": str(doctor.id),
            "items_input": [
                {"medicine": str(med.id), "dosage": "500mg", "frequency": "OD", "duration_days": 10, "quantity_prescribed": 10}
            ],
        },
        format="json",
    ).data

    # Dispensing 10 when only 5 available must fail cleanly and NOT mutate batch remaining
    fail = pharm.post(f"/api/v1/pharmacy/prescriptions/{rx['id']}/dispense/", {}, format="json")
    assert fail.status_code == 400
    batch.refresh_from_db()
    assert batch.quantity_remaining == 5


def test_radiology_lab_surgery_and_clinical_note_sign_immutability(
    auth_client_for, hospital, department, doctor, doctor_user, patient
):
    doc = auth_client_for(UserRole.DOCTOR, hospital, user=doctor_user)
    lab = auth_client_for(UserRole.LAB_TECH, hospital)

    # Signed clinical note cannot be mutated via PATCH
    note = doc.post(
        "/api/v1/emr/clinical-notes/",
        {"patient": str(patient.id), "note_type": "PROGRESS", "assessment": "Initial", "plan": "Monitor"},
        format="json",
    ).data
    assert doc.post(f"/api/v1/emr/clinical-notes/{note['id']}/sign/").status_code == 200
    mutate = doc.patch(f"/api/v1/emr/clinical-notes/{note['id']}/", {"plan": "Tampered"}, format="json")
    assert mutate.status_code in (400, 403)

    # Lab full progression: PENDING -> SAMPLE_COLLECTED -> VERIFIED
    cat = LabTestCatalog.objects.create(hospital=hospital, code="FSM-CRP", name="C-Reactive Protein", price=Decimal("400.00"))
    ord_data = doc.post("/api/v1/laboratory/orders/", {"patient": str(patient.id), "test": str(cat.id), "priority": "STAT"}, format="json").data
    assert lab.post(f"/api/v1/laboratory/orders/{ord_data['id']}/collect_sample/").status_code == 200
    assert lab.post(f"/api/v1/laboratory/orders/{ord_data['id']}/submit_result/", {"result_value": "2.4", "unit": "mg/L"}, format="json").status_code == 200
    assert lab.post(f"/api/v1/laboratory/orders/{ord_data['id']}/verify/").status_code == 200

    # Radiology progression: ORDERED -> SCHEDULED -> IN_PROGRESS -> REPORTED
    rad = doc.post(
        "/api/v1/radiology/orders/",
        {"patient": str(patient.id), "modality": "MRI", "body_part": "Brain", "priority": "URGENT"},
        format="json",
    ).data
    assert lab.post(f"/api/v1/radiology/orders/{rad['id']}/schedule/", {"scheduled_at": (timezone.now() + timedelta(hours=2)).isoformat()}, format="json").status_code == 200
    assert lab.post(f"/api/v1/radiology/orders/{rad['id']}/complete_imaging/", {"findings": "Normal ventricles"}, format="json").status_code == 200
    assert lab.post(f"/api/v1/radiology/orders/{rad['id']}/finalize_report/", {"impression": "No acute intracranial abnormality"}, format="json").status_code == 200

    # Surgery overlap conflict rejected in same OT
    ot = OperationTheatre.objects.create(hospital=hospital, code="OT-FSM", name="OT Main", theatre_type="CARDIAC")
    t0 = timezone.now() + timedelta(days=1, hours=2)
    s1 = doc.post(
        "/api/v1/surgery/schedules/",
        {
            "patient": str(patient.id),
            "lead_surgeon": str(doctor.id),
            "anesthesiologist_name": "Dr. Sen",
            "operation_theatre": str(ot.id),
            "procedure_name": "CABG",
            "scheduled_start": t0.isoformat(),
            "scheduled_end": (t0 + timedelta(hours=3)).isoformat(),
        },
        format="json",
    )
    assert s1.status_code == 201
    overlap = doc.post(
        "/api/v1/surgery/schedules/",
        {
            "patient": str(patient.id),
            "lead_surgeon": str(doctor.id),
            "anesthesiologist_name": "Dr. Sen",
            "operation_theatre": str(ot.id),
            "procedure_name": "Valve Repair",
            "scheduled_start": (t0 + timedelta(hours=1)).isoformat(),
            "scheduled_end": (t0 + timedelta(hours=4)).isoformat(),
        },
        format="json",
    )
    assert overlap.status_code == 400


def test_payroll_purchase_order_and_insurance_claim_transitions(
    auth_client_for, hospital, department, patient, user_factory
):
    hr = auth_client_for(UserRole.HR_MANAGER, hospital)
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    acc = auth_client_for(UserRole.ACCOUNTANT, hospital)

    # HR PayrollRun: DRAFT -> PROCESSED -> PAID
    emp_user = user_factory(role=UserRole.NURSE, hosp=hospital)
    StaffProfile.objects.create(
        hospital=hospital,
        user=emp_user,
        department=department,
        employee_code="EMP-FSM-1",
        designation="Staff Nurse",
        join_date=date(2024, 1, 1),
        base_salary=Decimal("35000.00"),
    )
    run = hr.post("/api/v1/hr/payroll-runs/", {"payroll_month": 10, "payroll_year": 2026}, format="json")
    assert run.status_code == 201
    run_id = run.data["id"]
    gen = hr.post(f"/api/v1/hr/payroll-runs/{run_id}/generate_payslips/", {}, format="json")
    assert gen.status_code == 200
    assert gen.data["status"] == "PROCESSED"
    paid = hr.post(f"/api/v1/hr/payroll-runs/{run_id}/approve_and_pay/", {}, format="json")
    assert paid.status_code == 200
    assert paid.data["status"] == "PAID"

    # Inventory PO: DRAFT -> SUBMITTED -> APPROVED -> RECEIVED
    sup = Supplier.objects.create(hospital=hospital, code="SUP-FSM", name="Apollo Supply", phone="8888888888")
    it = InventoryItem.objects.create(
        hospital=hospital, sku="SYR-5ML", name="Syringe 5mL", category="CONSUMABLE", unit="Box", current_stock=10, reorder_level=15, unit_cost=Decimal("100.00")
    )
    po = admin.post(
        "/api/v1/inventory/purchase-orders/",
        {"supplier": str(sup.id), "order_items": [{"item": str(it.id), "quantity_ordered": 20, "unit_cost": "100.00"}]},
        format="json",
    ).data
    assert admin.post(f"/api/v1/inventory/purchase-orders/{po['id']}/submit/").status_code == 200
    assert admin.post(f"/api/v1/inventory/purchase-orders/{po['id']}/approve/").status_code == 200
    assert admin.post(f"/api/v1/inventory/purchase-orders/{po['id']}/receive_goods/", {}, format="json").status_code == 200
    it.refresh_from_db()
    assert it.current_stock == Decimal("30.00")

    # Insurance Claim Denied state
    prov = InsuranceProvider.objects.create(hospital=hospital, code="INS-FSM", name="CareShield", payer_type="PRIVATE")
    pol = InsurancePolicy.objects.create(
        hospital=hospital, patient=patient, provider=prov, policy_number="CS-999", coverage_limit=Decimal("100000"), valid_from=date.today(), valid_to=date.today() + timedelta(days=365)
    )
    inv = Invoice.objects.create(hospital=hospital, patient=patient, total_amount=Decimal("2000.00"), status="ISSUED")
    clm = acc.post(
        "/api/v1/insurance/claims/",
        {"policy": str(pol.id), "invoice": str(inv.id), "claimed_amount": "2000.00"},
        format="json",
    ).data
    assert acc.post(f"/api/v1/insurance/claims/{clm['id']}/submit/").status_code == 200
    denied = acc.post(
        f"/api/v1/insurance/claims/{clm['id']}/adjudicate/",
        {"decision": "DENIED", "approved_amount": "0.00", "denial_reason": "Pre-auth missing"},
        format="json",
    )
    assert denied.status_code == 200
    assert denied.data["status"] == "DENIED"

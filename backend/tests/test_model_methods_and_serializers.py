"""Comprehensive unit tests for MediCore model __str__, clean(), properties, and serializer validation."""
from __future__ import annotations

from datetime import date, time, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.analytics.models import AIForecastRun, ReportSnapshot
from apps.appointments.models import Appointment, AppointmentQueue
from apps.billing.models import Invoice, InvoiceLineItem, Payment
from apps.doctors.models import DoctorSchedule
from apps.emergency.models import EmergencyVisit, TriageAssessment
from apps.emr.models import Allergy, ClinicalNote, Diagnosis, MedicalRecord, VitalSign
from apps.hospitals.models import SystemConfiguration
from apps.hr.models import AttendanceRecord, PayrollRun, Payslip, ShiftSchedule, StaffProfile
from apps.insurance.models import InsuranceClaim, InsurancePolicy, InsuranceProvider
from apps.inventory.models import (
    InventoryItem,
    PurchaseOrder,
    PurchaseOrderItem,
    StockTransaction,
    Supplier,
)
from apps.ipd.models import DischargeSummary, IPDAdmission, IPDRoundNote
from apps.laboratory.models import LabOrder, LabResult, LabTestCatalog
from apps.notifications.models import Notification, NotificationTemplate
from apps.nursing.models import MedicationAdministration, NursingCarePlan, NursingShiftHandover
from apps.opd.models import OPDVisit
from apps.patients.models import PatientDocument
from apps.pharmacy.models import (
    Medicine,
    MedicineBatch,
    PharmacyDispense,
    Prescription,
    PrescriptionItem,
)
from apps.radiology.models import ImagingRecord, RadiologyOrder
from apps.surgery.models import OperationTheatre, SurgerySchedule
from apps.wards.models import BedAllocation
from django.core.exceptions import ValidationError
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_hospital_department_config_str_and_fields(hospital, department):
    assert hospital.code in str(hospital)
    assert department.name in str(department)
    cfg = SystemConfiguration.objects.create(hospital=hospital, key="timezone", value_json={"tz": "IST"})
    assert "timezone" in str(cfg)
    global_cfg = SystemConfiguration.objects.create(key="platform_name", value_json={"name": "MediCore"})
    assert "GLOBAL" in str(global_cfg)


def test_user_mfa_encryption_and_lockout_property(user_factory, hospital):
    u = user_factory(role=UserRole.DOCTOR, hosp=hospital)
    u.set_mfa_secret("deadbeef12345678")
    assert u.get_mfa_secret() == "deadbeef12345678"
    assert u.is_locked is False
    u.locked_until = timezone.now() + timedelta(minutes=10)
    assert u.is_locked is True
    assert u.role in str(u)


def test_patient_mrn_and_full_name(patient, hospital):
    assert patient.mrn.startswith("MRN-")
    assert "Rohan" in patient.full_name
    assert patient.mrn in str(patient)
    doc = PatientDocument.objects.create(hospital=hospital, patient=patient, document_type="OTHER", title="ID Scan")
    assert "ID Scan" in str(doc)


def test_emr_models_str_and_vital_bmi_zero_height(hospital, patient, doctor_user):
    mr = MedicalRecord.objects.create(hospital=hospital, patient=patient, primary_complaint="Checkup")
    assert "EMR-" in str(mr)
    v = VitalSign.objects.create(hospital=hospital, patient=patient, recorded_by=doctor_user, weight_kg=Decimal("70"), height_cm=None)
    assert v.bmi is None
    a = Allergy.objects.create(hospital=hospital, patient=patient, allergen="Sulfa", reaction="Rash")
    assert "Sulfa" in str(a)
    d = Diagnosis.objects.create(hospital=hospital, patient=patient, doctor=doctor_user, icd10_code="E11", description="T2DM")
    assert "E11" in str(d)
    cn = ClinicalNote.objects.create(hospital=hospital, patient=patient, author=doctor_user, assessment="Stable")
    assert "SOAP" in str(cn)


def test_doctor_appointment_opd_ipd_emergency_str(hospital, department, doctor, doctor_user, patient, ward_and_bed):
    ward, bed = ward_and_bed
    assert doctor.specialization in str(doctor)
    sched = DoctorSchedule.objects.create(hospital=hospital, doctor=doctor, day_of_week=2, start_time=time(9, 0), end_time=time(12, 0))
    assert sched.doctor == doctor

    appt = Appointment.objects.create(
        hospital=hospital, patient=patient, doctor=doctor, department=department, scheduled_date=date.today(), scheduled_time=time(14, 0)
    )
    assert appt.appointment_number.startswith("APT-")
    q = AppointmentQueue.objects.create(hospital=hospital, appointment=appt, token_number=1)
    assert q.token_number == 1

    opd = OPDVisit.objects.create(hospital=hospital, patient=patient, doctor=doctor, department=department, chief_complaint="Fever")
    assert opd.visit_number.startswith("OPD-")

    ipd = IPDAdmission.objects.create(hospital=hospital, patient=patient, attending_doctor=doctor, department=department, ward=ward, bed=bed, admission_reason="Obs")
    assert ipd.admission_number.startswith("IPD-")
    rn = IPDRoundNote.objects.create(hospital=hospital, admission=ipd, doctor=doctor, observations="Stable")
    assert rn.admission == ipd
    ds = DischargeSummary.objects.create(hospital=hospital, admission=ipd, patient=patient, prepared_by=doctor_user, final_diagnosis="Recovered")
    assert ds.patient == patient

    er = EmergencyVisit.objects.create(hospital=hospital, patient=patient, chief_complaint="Fall")
    assert er.er_number.startswith("ER-")
    tr = TriageAssessment.objects.create(hospital=hospital, emergency_visit=er, triaged_by=doctor_user, esi_level=3)
    assert tr.esi_level == 3


def test_wards_nursing_surgery_str_and_clean(hospital, department, doctor, doctor_user, patient, ward_and_bed):
    ward, bed = ward_and_bed
    assert ward.name in str(ward)
    assert bed.bed_number in str(bed)
    alloc = BedAllocation.objects.create(hospital=hospital, bed=bed, patient=patient, allocated_by=doctor_user)
    assert alloc.is_current is True

    cp = NursingCarePlan.objects.create(hospital=hospital, patient=patient, nurse=doctor_user, care_diagnosis="Risk of falls", goals="Safe", interventions="Bed rails")
    assert cp.patient == patient
    mar = MedicationAdministration.objects.create(hospital=hospital, patient=patient, medicine_name="Aspirin", dose="75mg", scheduled_time=timezone.now())
    assert "Aspirin" in str(mar)
    ho = NursingShiftHandover.objects.create(hospital=hospital, ward=ward, outgoing_nurse=doctor_user, shift_date=date.today(), shift_type="NIGHT")
    assert ho.ward == ward

    ot = OperationTheatre.objects.create(hospital=hospital, code="OT-U1", name="General OT")
    assert ot.code in str(ot)
    surg = SurgerySchedule.objects.create(
        hospital=hospital,
        patient=patient,
        lead_surgeon=doctor,
        operation_theatre=ot,
        procedure_name="Hernia repair",
        scheduled_start=timezone.now() + timedelta(hours=2),
        scheduled_end=timezone.now() + timedelta(hours=1),  # Invalid: end before start
    )
    with pytest.raises(ValidationError):
        surg.clean()


def test_pharmacy_lab_radiology_billing_insurance_inventory_hr_models(
    hospital, department, doctor, doctor_user, patient
):
    med = Medicine.objects.create(hospital=hospital, sku="MOD-1", name="Metformin", generic_name="Metformin", unit_price=Decimal("4"))
    batch = MedicineBatch.objects.create(
        hospital=hospital, medicine=med, batch_number="MB-1", quantity_received=20, quantity_remaining=20, expiry_date=date.today() + timedelta(days=60), cost_price=Decimal("2")
    )
    assert batch.medicine == med
    rx = Prescription.objects.create(hospital=hospital, patient=patient, doctor=doctor)
    assert rx.prescription_number.startswith("RX-")
    rxi = PrescriptionItem.objects.create(hospital=hospital, prescription=rx, medicine=med, dosage="500mg", frequency="BID", duration_days=5, quantity_prescribed=10)
    assert rxi.medicine == med
    disp = PharmacyDispense.objects.create(hospital=hospital, prescription=rx, dispensed_by=doctor_user, total_amount=Decimal("40"))
    assert disp.total_amount == Decimal("40")

    cat = LabTestCatalog.objects.create(hospital=hospital, code="MOD-L", name="HbA1c", price=Decimal("500"))
    lo = LabOrder.objects.create(hospital=hospital, patient=patient, ordered_by=doctor_user, test=cat)
    lr = LabResult.objects.create(hospital=hospital, lab_order=lo, result_value="6.2", reference_range="<5.7", unit="%", is_abnormal=True)
    assert lr.is_abnormal is True

    ro = RadiologyOrder.objects.create(hospital=hospital, patient=patient, ordered_by=doctor_user, modality="MRI", body_part="Brain")
    ir = ImagingRecord.objects.create(hospital=hospital, radiology_order=ro, performed_by=doctor_user, impression="Normal")
    assert ir.study_uid

    inv = Invoice.objects.create(hospital=hospital, patient=patient, paid_amount=Decimal("50"))
    li = InvoiceLineItem.objects.create(hospital=hospital, invoice=inv, service_type="LAB", description="HbA1c", quantity=1, unit_price=Decimal("200"))
    inv.refresh_from_db()
    assert inv.balance_due == Decimal("150.00")
    assert li.line_total == Decimal("200.00")
    pay = Payment.objects.create(hospital=hospital, invoice=inv, patient=patient, amount=Decimal("50"), received_by=doctor_user)
    assert pay.payment_number.startswith("PAY-")

    prov = InsuranceProvider.objects.create(hospital=hospital, code="IP-1", name="Insurer")
    pol = InsurancePolicy.objects.create(
        hospital=hospital, patient=patient, provider=prov, policy_number="P-99", coverage_limit=Decimal("10000"), valid_from=date.today(), valid_to=date.today() + timedelta(days=30)
    )
    clm = InsuranceClaim.objects.create(hospital=hospital, policy=pol, invoice=inv, claimed_amount=Decimal("200"))
    assert clm.claim_number.startswith("CLM-")

    sup = Supplier.objects.create(hospital=hospital, code="SUP-M", name="Sup", phone="123")
    ii = InventoryItem.objects.create(hospital=hospital, sku="II-M", name="Cotton", unit_cost=Decimal("10"))
    po = PurchaseOrder.objects.create(hospital=hospital, supplier=sup, created_by=doctor_user)
    poi = PurchaseOrderItem.objects.create(hospital=hospital, purchase_order=po, item=ii, quantity_ordered=5, unit_cost=Decimal("10"))
    st = StockTransaction.objects.create(hospital=hospital, item=ii, transaction_type="IN", quantity=Decimal("5"), performed_by=doctor_user)
    assert poi.purchase_order == po and st.item == ii

    sp = StaffProfile.objects.create(hospital=hospital, user=doctor_user, department=department, employee_code="EMP-M1", designation="MD", join_date=date.today(), base_salary=Decimal("90000"))
    sh = ShiftSchedule.objects.create(hospital=hospital, staff=sp, shift_date=date.today(), start_time=time(8, 0), end_time=time(16, 0))
    att = AttendanceRecord.objects.create(hospital=hospital, staff=sp, date=date.today(), status="PRESENT", hours_worked=Decimal("8.00"))
    pr = PayrollRun.objects.create(hospital=hospital, payroll_month=11, payroll_year=2026)
    slip = Payslip.objects.create(hospital=hospital, payroll_run=pr, staff=sp, basic_salary=Decimal("90000"), net_salary=Decimal("81000"))
    assert sh.staff == sp and att.staff == sp and slip.net_salary == Decimal("81000")

    notif = Notification.objects.create(hospital=hospital, recipient=doctor_user, title="Hi", message="Test")
    tpl = NotificationTemplate.objects.create(hospital=hospital, code="T1", channel="EMAIL", subject_template="S", body_template="B")
    snap = ReportSnapshot.objects.create(hospital=hospital, report_type="OPS", title="Daily", generated_by=doctor_user)
    run = AIForecastRun.objects.create(hospital=hospital, model_name="noshow", created_by=doctor_user)
    assert notif.title in str(notif) and tpl.code in str(tpl) and snap.title == "Daily" and run.model_name == "noshow"

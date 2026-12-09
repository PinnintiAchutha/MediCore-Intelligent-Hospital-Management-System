"""Cross-hospital multi-tenancy isolation tests across all clinical and operational tables."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.billing.models import Invoice
from apps.doctors.models import Doctor
from apps.emergency.models import EmergencyVisit
from apps.emr.models import Allergy, Diagnosis, MedicalRecord, VitalSign
from apps.hr.models import StaffProfile
from apps.inventory.models import InventoryItem
from apps.ipd.models import IPDAdmission
from apps.laboratory.models import LabOrder, LabTestCatalog
from apps.opd.models import OPDVisit
from apps.patients.models import Patient
from apps.pharmacy.models import Medicine
from apps.radiology.models import RadiologyOrder
from apps.surgery.models import OperationTheatre, SurgerySchedule
from apps.wards.models import Bed, Ward
from django.utils import timezone

pytestmark = pytest.mark.django_db


def test_hospital_b_records_are_completely_invisible_to_hospital_a_admin(
    auth_client_for, hospital, second_hospital, second_department, user_factory
):
    admin_h1 = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    u_doc2 = user_factory(role=UserRole.DOCTOR, hosp=second_hospital)
    doc2 = Doctor.objects.create(
        hospital=second_hospital,
        user=u_doc2,
        department=second_department,
        license_number="LIC-ISO-2",
        specialization="Pediatrics",
        consultation_fee=Decimal("500.00"),
    )
    u_pat2 = user_factory(role=UserRole.PATIENT, hosp=second_hospital)
    pat2 = Patient.objects.create(
        hospital=second_hospital,
        user=u_pat2,
        first_name="Isolated",
        last_name="HospitalTwo",
        date_of_birth=date(1993, 7, 19),
        gender="FEMALE",
        phone="9876500002",
    )
    rec2 = MedicalRecord.objects.create(hospital=second_hospital, patient=pat2, primary_complaint="Isolated H2")
    vit2 = VitalSign.objects.create(hospital=second_hospital, patient=pat2, recorded_by=u_doc2, heart_rate_bpm=75)
    alg2 = Allergy.objects.create(hospital=second_hospital, patient=pat2, allergen="Latex", severity="SEVERE")
    dx2 = Diagnosis.objects.create(hospital=second_hospital, patient=pat2, icd10_code="J00", description="Cold")
    opd2 = OPDVisit.objects.create(hospital=second_hospital, patient=pat2, doctor=doc2, department=second_department, chief_complaint="Cough")
    er2 = EmergencyVisit.objects.create(hospital=second_hospital, patient=pat2, arrival_mode="WALK_IN", chief_complaint="Cut")
    ward2 = Ward.objects.create(hospital=second_hospital, department=second_department, code="H2-W1", name="H2 General", ward_type="GENERAL", total_beds=5)
    bed2 = Bed.objects.create(hospital=second_hospital, ward=ward2, bed_number="H2-B1", bed_type="STANDARD")
    adm2 = IPDAdmission.objects.create(hospital=second_hospital, patient=pat2, attending_doctor=doc2, department=second_department, ward=ward2, bed=bed2, admission_type="ELECTIVE", admission_reason="H2 Stay")
    med2 = Medicine.objects.create(hospital=second_hospital, sku="H2-MED", name="H2 Med", unit_price=Decimal("10.00"))
    cat2 = LabTestCatalog.objects.create(hospital=second_hospital, code="H2-LAB", name="H2 Test", price=Decimal("100.00"))
    lo2 = LabOrder.objects.create(hospital=second_hospital, patient=pat2, ordered_by=u_doc2, test=cat2)
    ro2 = RadiologyOrder.objects.create(hospital=second_hospital, patient=pat2, ordered_by=u_doc2, modality="XRAY", body_part="Hand")
    inv2 = Invoice.objects.create(hospital=second_hospital, patient=pat2, total_amount=Decimal("900.00"))
    item2 = InventoryItem.objects.create(hospital=second_hospital, sku="H2-INV", name="H2 Swabs")
    staff2 = StaffProfile.objects.create(hospital=second_hospital, user=u_doc2, department=second_department, employee_code="H2-EMP", designation="MD", join_date=date(2024, 1, 1), base_salary=Decimal("80000"))
    ot2 = OperationTheatre.objects.create(hospital=second_hospital, code="H2-OT", name="H2 OT", theatre_type="GENERAL")
    surg2 = SurgerySchedule.objects.create(
        hospital=second_hospital,
        patient=pat2,
        lead_surgeon=doc2,
        anesthesiologist_name="Dr. X",
        operation_theatre=ot2,
        procedure_name="H2 Op",
        scheduled_start=timezone.now() + timedelta(days=2),
        scheduled_end=timezone.now() + timedelta(days=2, hours=2),
    )

    isolated_urls = [
        f"/api/v1/patients/patients/{pat2.id}/",
        f"/api/v1/emr/medical-records/{rec2.id}/",
        f"/api/v1/emr/vitals/{vit2.id}/",
        f"/api/v1/emr/allergies/{alg2.id}/",
        f"/api/v1/emr/diagnoses/{dx2.id}/",
        f"/api/v1/doctors/doctors/{doc2.id}/",
        f"/api/v1/opd/visits/{opd2.id}/",
        f"/api/v1/emergency/visits/{er2.id}/",
        f"/api/v1/wards/wards/{ward2.id}/",
        f"/api/v1/wards/beds/{bed2.id}/",
        f"/api/v1/ipd/admissions/{adm2.id}/",
        f"/api/v1/pharmacy/medicines/{med2.id}/",
        f"/api/v1/laboratory/orders/{lo2.id}/",
        f"/api/v1/radiology/orders/{ro2.id}/",
        f"/api/v1/billing/invoices/{inv2.id}/",
        f"/api/v1/inventory/items/{item2.id}/",
        f"/api/v1/hr/staff/{staff2.id}/",
        f"/api/v1/surgery/schedules/{surg2.id}/",
    ]
    for url in isolated_urls:
        res = admin_h1.get(url)
        assert res.status_code in (403, 404), f"Tenant leak at {url}: got {res.status_code}"

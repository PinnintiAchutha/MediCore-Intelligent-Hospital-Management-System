"""Idempotent synthetic dataset generator for MediCore across all 22 Django apps."""
from __future__ import annotations

from datetime import date, time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import RolePermissionPolicy, User, UserRole, UserSession
from apps.analytics.models import AIForecastRun, ReportSnapshot
from apps.appointments.models import Appointment, AppointmentQueue
from apps.audit.models import AuditLog, SecurityAlert
from apps.billing.models import Invoice, InvoiceLineItem, Payment
from apps.doctors.models import Doctor, DoctorSchedule
from apps.emergency.models import EmergencyVisit, TriageAssessment
from apps.emr.models import Allergy, ClinicalNote, Diagnosis, MedicalRecord, VitalSign
from apps.hospitals.models import Department, Hospital, SystemConfiguration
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
from apps.nursing.models import (
    MedicationAdministration,
    NursingCarePlan,
    NursingShiftHandover,
)
from apps.opd.models import OPDVisit
from apps.patients.models import Patient, PatientDocument
from apps.pharmacy.models import (
    Medicine,
    MedicineBatch,
    PharmacyDispense,
    Prescription,
    PrescriptionItem,
)
from apps.radiology.models import ImagingRecord, RadiologyOrder
from apps.surgery.models import OperationTheatre, SurgerySchedule
from apps.wards.models import Bed, BedAllocation, Ward

DEMO_PASSWORD = "MediCore@2026!"


class Command(BaseCommand):
    help = "Seed an idempotent, realistic multi-hospital synthetic dataset for MediCore."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete existing MediCore domain records before re-seeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options.get("reset"):
            self._reset_database()

        now = timezone.now()
        today = timezone.localdate()

        hospitals = self._seed_hospitals()
        h1, h2 = hospitals["MC-CENTRAL"], hospitals["MC-NORTH"]

        departments = self._seed_departments(h1, h2)
        users = self._seed_users(h1, h2)
        self._seed_system_configs(h1, h2)
        doctors = self._seed_doctors(h1, h2, departments, users)
        patients = self._seed_patients(h1, h2, users, doctors, now, today)
        wards, beds = self._seed_wards_and_beds(h1, h2, departments)
        ipd_admissions = self._seed_ipd_and_nursing(
            h1, h2, departments, doctors, patients, wards, beds, users, now
        )
        self._seed_appointments_and_opd(h1, h2, departments, doctors, patients, now, today)
        self._seed_emergency(h1, h2, doctors, patients, users, now)
        self._seed_pharmacy(h1, h2, doctors, patients, users, ipd_admissions, now, today)
        self._seed_laboratory(h1, h2, patients, users, now)
        self._seed_radiology(h1, h2, patients, users, now)
        invoices = self._seed_billing_and_insurance(h1, h2, patients, users, now, today)
        self._seed_inventory(h1, h2, users, today)
        self._seed_hr(h1, h2, departments, users, today, now)
        self._seed_surgery(h1, h2, doctors, patients, now)
        self._seed_notifications_and_security(h1, h2, users, invoices, now)

        self.stdout.write(
            self.style.SUCCESS(
                "MediCore synthetic dataset seeded successfully "
                f"(2 hospitals, {len(departments)} departments, {len(doctors)} doctors, "
                f"{len(patients)} patients, {len(beds)} beds)."
            )
        )

    def _reset_database(self) -> None:
        self.stdout.write(self.style.WARNING("Resetting MediCore domain tables..."))
        models_in_delete_order = [
            AIForecastRun,
            ReportSnapshot,
            Notification,
            NotificationTemplate,
            SecurityAlert,
            AuditLog,
            SurgerySchedule,
            OperationTheatre,
            Payslip,
            PayrollRun,
            AttendanceRecord,
            ShiftSchedule,
            StaffProfile,
            StockTransaction,
            PurchaseOrderItem,
            PurchaseOrder,
            InventoryItem,
            Supplier,
            InsuranceClaim,
            InsurancePolicy,
            InsuranceProvider,
            Payment,
            InvoiceLineItem,
            Invoice,
            ImagingRecord,
            RadiologyOrder,
            LabResult,
            LabOrder,
            LabTestCatalog,
            PharmacyDispense,
            PrescriptionItem,
            Prescription,
            MedicineBatch,
            Medicine,
            NursingShiftHandover,
            MedicationAdministration,
            NursingCarePlan,
            TriageAssessment,
            EmergencyVisit,
            BedAllocation,
            DischargeSummary,
            IPDRoundNote,
            IPDAdmission,
            Bed,
            Ward,
            OPDVisit,
            AppointmentQueue,
            Appointment,
            ClinicalNote,
            Diagnosis,
            Allergy,
            VitalSign,
            MedicalRecord,
            PatientDocument,
            Patient,
            DoctorSchedule,
            Doctor,
            SystemConfiguration,
            Department,
            UserSession,
            RolePermissionPolicy,
            User,
            Hospital,
        ]
        for model in models_in_delete_order:
            model.objects.all().delete()

    def _seed_hospitals(self) -> dict[str, Hospital]:
        specs = [
            {
                "code": "MC-CENTRAL",
                "name": "Metro General Hospital",
                "license_number": "LIC-MC-CENTRAL-2026",
                "hospital_type": "GENERAL",
                "address": "100 Health Plaza, Downtown Medical District",
                "city": "Bengaluru",
                "state": "Karnataka",
                "country": "India",
                "postal_code": "560001",
                "phone": "+91-80-4000-1000",
                "email": "contact@metrogeneral.medicore.local",
                "website": "https://metrogeneral.medicore.local",
                "bed_capacity": 240,
                "icu_capacity": 40,
                "emergency_24x7": True,
                "accreditation": "NABH & JCI",
                "timezone": "Asia/Kolkata",
            },
            {
                "code": "MC-NORTH",
                "name": "Northside Specialty Center",
                "license_number": "LIC-MC-NORTH-2026",
                "hospital_type": "SPECIALTY",
                "address": "450 North Ridge Avenue, Sector 12",
                "city": "Hyderabad",
                "state": "Telangana",
                "country": "India",
                "postal_code": "500032",
                "phone": "+91-40-4100-2000",
                "email": "contact@northside.medicore.local",
                "website": "https://northside.medicore.local",
                "bed_capacity": 140,
                "icu_capacity": 24,
                "emergency_24x7": True,
                "accreditation": "NABH",
                "timezone": "Asia/Kolkata",
            },
        ]
        result = {}
        for spec in specs:
            hospital, _ = Hospital.objects.update_or_create(
                code=spec["code"],
                defaults=spec,
            )
            result[spec["code"]] = hospital
        return result

    def _seed_departments(self, h1: Hospital, h2: Hospital) -> dict[str, Department]:
        dept_specs = [
            (h1, "CARD", "Cardiology", "CLINICAL", "Dr. Arjun Rao", "Floor 3", "301", Decimal("4500000.00")),
            (h1, "NEUR", "Neurology", "CLINICAL", "Dr. Kavita Mehta", "Floor 4", "401", Decimal("3200000.00")),
            (h1, "ORTH", "Orthopedics & Trauma", "SURGICAL", "Dr. Vikram Patel", "Floor 2", "205", Decimal("3800000.00")),
            (h1, "PEDI", "Pediatrics", "CLINICAL", "Dr. Sneha Iyer", "Floor 2", "210", Decimal("2400000.00")),
            (h1, "EMER", "Emergency & Trauma Care", "EMERGENCY", "Dr. Arjun Rao", "Ground", "100", Decimal("4100000.00")),
            (h1, "PHAR", "Central Pharmacy", "PHARMACY", "Rohan Kulkarni", "Ground", "115", Decimal("2900000.00")),
            (h1, "LAB", "Clinical Pathology & Lab", "DIAGNOSTIC", "Meera Nair", "Floor 1", "130", Decimal("2200000.00")),
            (h2, "ONCO", "Medical Oncology", "CLINICAL", "Dr. Divya Nair", "Floor 3", "310", Decimal("3600000.00")),
            (h2, "CARD", "Interventional Cardiology", "CLINICAL", "Dr. Divya Nair", "Floor 2", "202", Decimal("3400000.00")),
            (h2, "RADI", "Diagnostic Radiology", "DIAGNOSTIC", "Dr. Sanjay Menon", "Floor 1", "120", Decimal("2700000.00")),
            (h2, "SURG", "Minimally Invasive Surgery", "SURGICAL", "Dr. Divya Nair", "Floor 4", "410", Decimal("3900000.00")),
            (h2, "EMER", "Northside Acute Emergency", "EMERGENCY", "Dr. Divya Nair", "Ground", "101", Decimal("2500000.00")),
        ]
        departments = {}
        for hospital, code, name, dtype, head, floor, ext, budget in dept_specs:
            dept, _ = Department.objects.update_or_create(
                hospital=hospital,
                code=code,
                defaults={
                    "name": name,
                    "department_type": dtype,
                    "head_name": head,
                    "floor": floor,
                    "phone_extension": ext,
                    "annual_budget": budget,
                    "description": f"{name} unit at {hospital.name}",
                },
            )
            departments[f"{hospital.code}:{code}"] = dept
        return departments

    def _seed_users(self, h1: Hospital, h2: Hospital) -> dict[str, User]:
        user_specs = [
            # Canonical 10 demo users
            ("superadmin@medicore.local", "Aarav", "Sharma", UserRole.SUPER_ADMIN, None, "EMP-SA-001", True, True),
            ("admin@medicore.local", "Priya", "Deshmukh", UserRole.HOSPITAL_ADMIN, h1, "EMP-MC-001", True, False),
            ("doctor@medicore.local", "Arjun", "Rao", UserRole.DOCTOR, h1, "EMP-MC-002", False, False),
            ("nurse@medicore.local", "Ananya", "Sen", UserRole.NURSE, h1, "EMP-MC-003", False, False),
            ("reception@medicore.local", "Karan", "Verma", UserRole.RECEPTIONIST, h1, "EMP-MC-004", False, False),
            ("pharmacist@medicore.local", "Rohan", "Kulkarni", UserRole.PHARMACIST, h1, "EMP-MC-005", False, False),
            ("lab@medicore.local", "Meera", "Krishnan", UserRole.LAB_TECH, h1, "EMP-MC-006", False, False),
            ("accountant@medicore.local", "Siddharth", "Joshi", UserRole.ACCOUNTANT, h1, "EMP-MC-007", False, False),
            ("hr@medicore.local", "Neha", "Kapoor", UserRole.HR_MANAGER, h1, "EMP-MC-008", False, False),
            ("patient@medicore.local", "Rahul", "Bansal", UserRole.PATIENT, h1, "", False, False),
            # Additional doctors & Northside staff
            ("dr.mehta@medicore.local", "Kavita", "Mehta", UserRole.DOCTOR, h1, "EMP-MC-009", False, False),
            ("dr.patel@medicore.local", "Vikram", "Patel", UserRole.DOCTOR, h1, "EMP-MC-010", False, False),
            ("dr.nair@medicore.local", "Divya", "Nair", UserRole.DOCTOR, h2, "EMP-NR-001", False, False),
            ("admin.north@medicore.local", "Suresh", "Reddy", UserRole.HOSPITAL_ADMIN, h2, "EMP-NR-002", True, False),
            ("nurse.north@medicore.local", "Lakshmi", "Menon", UserRole.NURSE, h2, "EMP-NR-003", False, False),
        ]
        users: dict[str, User] = {}
        for idx, (email, first, last, role, hospital, emp_id, is_staff, is_superuser) in enumerate(user_specs, start=1):
            user = User.objects.filter(email=email).first()
            if user is None:
                user = User.objects.create_user(
                    email=email,
                    password=DEMO_PASSWORD,
                    username=email.split("@")[0],
                    first_name=first,
                    last_name=last,
                    role=role,
                    hospital=hospital,
                    phone=f"+91-98000{10000 + idx:05d}",
                    employee_id=emp_id,
                    is_staff=is_staff,
                    is_superuser=is_superuser,
                    is_active=True,
                )
            else:
                user.first_name = first
                user.last_name = last
                user.role = role
                user.hospital = hospital
                user.employee_id = emp_id
                user.is_staff = is_staff
                user.is_superuser = is_superuser
                user.is_active = True
                if not user.check_password(DEMO_PASSWORD):
                    user.set_password(DEMO_PASSWORD)
                user.save()
            users[email] = user
        return users

    def _seed_system_configs(self, h1: Hospital, h2: Hospital) -> None:
        configs = [
            (None, "AI_FORECAST_HORIZON_DAYS", {"days": 14, "confidence_level": 0.95}, "AI_ML", "Default admission forecast window."),
            (None, "SECURITY_PASSWORD_ROTATION_DAYS", {"days": 90, "mfa_recommended": True}, "SECURITY", "Enterprise password policy."),
            (h1, "BILLING_TAX_RATE", {"gst_pct": 5.0, "currency": "INR"}, "BILLING", "Hospital tax and currency rules."),
            (h2, "BILLING_TAX_RATE", {"gst_pct": 5.0, "currency": "INR"}, "BILLING", "Hospital tax and currency rules."),
        ]
        for hospital, key, val, cat, desc in configs:
            SystemConfiguration.objects.update_or_create(
                hospital=hospital,
                key=key,
                defaults={"value_json": val, "category": cat, "description": desc},
            )

    def _seed_doctors(
        self,
        h1: Hospital,
        h2: Hospital,
        departments: dict[str, Department],
        users: dict[str, User],
    ) -> list[Doctor]:
        doc_specs = [
            (
                users["doctor@medicore.local"],
                h1,
                departments["MC-CENTRAL:CARD"],
                "MCI-2016-11042",
                "Interventional Cardiology",
                "MD, DM (Cardiology)",
                Decimal("1200.00"),
                14,
                "AVAILABLE",
                "OPD-301",
            ),
            (
                users["dr.mehta@medicore.local"],
                h1,
                departments["MC-CENTRAL:NEUR"],
                "MCI-2018-22419",
                "Neurology & Stroke",
                "MD, DM (Neurology)",
                Decimal("1100.00"),
                11,
                "AVAILABLE",
                "OPD-402",
            ),
            (
                users["dr.patel@medicore.local"],
                h1,
                departments["MC-CENTRAL:ORTH"],
                "MCI-2015-30981",
                "Orthopedic Trauma & Joint Replacement",
                "MS (Orthopedics)",
                Decimal("1000.00"),
                16,
                "IN_SURGERY",
                "OPD-205",
            ),
            (
                users["dr.nair@medicore.local"],
                h2,
                departments["MC-NORTH:ONCO"],
                "MCI-2017-44810",
                "Medical Oncology",
                "MD, DM (Oncology)",
                Decimal("1500.00"),
                12,
                "AVAILABLE",
                "OPD-310",
            ),
        ]
        doctors: list[Doctor] = []
        for user, hospital, dept, lic, spec, qual, fee, exp, status, room in doc_specs:
            doc, _ = Doctor.objects.update_or_create(
                user=user,
                defaults={
                    "hospital": hospital,
                    "department": dept,
                    "license_number": lic,
                    "specialization": spec,
                    "qualification": qual,
                    "consultation_fee": fee,
                    "experience_years": exp,
                    "availability_status": status,
                    "max_daily_appointments": 28,
                    "bio": f"Senior consultant in {spec} at {hospital.name}.",
                },
            )
            for day in range(5):  # Mon-Fri
                DoctorSchedule.objects.update_or_create(
                    hospital=hospital,
                    doctor=doc,
                    day_of_week=day,
                    start_time=time(9, 0),
                    defaults={
                        "end_time": time(17, 0),
                        "slot_duration_minutes": 15,
                        "room_number": room,
                    },
                )
            doctors.append(doc)
        return doctors

    def _seed_patients(
        self,
        h1: Hospital,
        h2: Hospital,
        users: dict[str, User],
        doctors: list[Doctor],
        now,
        today: date,
    ) -> list[Patient]:
        patient_names = [
            ("Rahul", "Bansal", "MALE", "O+", date(1988, 4, 14)),
            ("Aisha", "Khan", "FEMALE", "A+", date(1992, 9, 21)),
            ("Suresh", "Iyer", "MALE", "B+", date(1967, 1, 30)),
            ("Meenakshi", "Pillai", "FEMALE", "AB+", date(1975, 11, 5)),
            ("Raghav", "Menon", "MALE", "O-", date(1959, 6, 18)),
            ("Deepika", "Jain", "FEMALE", "A+", date(1995, 3, 12)),
            ("Karthik", "Subramanian", "MALE", "B+", date(1983, 8, 25)),
            ("Nandini", "Gowda", "FEMALE", "O+", date(1990, 12, 3)),
            ("Farhan", "Ali", "MALE", "A-", date(1978, 7, 19)),
            ("Pooja", "Agarwal", "FEMALE", "B-", date(1986, 2, 27)),
            ("Manoj", "Tiwari", "MALE", "O+", date(1964, 10, 9)),
            ("Shreya", "Mukherjee", "FEMALE", "AB-", date(1999, 5, 16)),
            ("Harish", "Bhat", "MALE", "A+", date(1971, 3, 28)),
            ("Swati", "Kulkarni", "FEMALE", "B+", date(1989, 8, 11)),
            ("Gautam", "Chatterjee", "MALE", "O+", date(1955, 12, 22)),
            ("Ritika", "Srivastava", "FEMALE", "A+", date(1994, 4, 7)),
            ("Vivek", "Saxena", "MALE", "B+", date(1981, 9, 15)),
            # 8 Northside patients
            ("Prakash", "Rao", "MALE", "O+", date(1973, 1, 14)),
            ("Kavya", "Reddy", "FEMALE", "A+", date(1991, 6, 29)),
            ("Nikhil", "Choudhary", "MALE", "B+", date(1985, 11, 17)),
            ("Sonal", "Desai", "FEMALE", "AB+", date(1979, 2, 8)),
            ("Tarun", "Malhotra", "MALE", "O-", date(1962, 5, 24)),
            ("Bhavna", "Joshi", "FEMALE", "A+", date(1996, 10, 1)),
            ("Imran", "Siddiqui", "MALE", "B+", date(1974, 8, 13)),
            ("Anjali", "Hegde", "FEMALE", "O+", date(1988, 3, 6)),
        ]
        diagnoses_catalog = [
            ("I10", "Essential (primary) hypertension", "CHRONIC"),
            ("E11.9", "Type 2 diabetes mellitus without complications", "CHRONIC"),
            ("J18.9", "Community-acquired pneumonia, unspecified", "ACTIVE"),
            ("I25.10", "Atherosclerotic heart disease of native coronary artery", "ACTIVE"),
            ("M54.5", "Low back pain", "ACTIVE"),
            ("G43.909", "Migraine, unspecified", "ACTIVE"),
            ("C50.919", "Malignant neoplasm of breast, unspecified", "ACTIVE"),
        ]
        allergens = [
            ("Penicillin", "DRUG", "Rash and urticaria", "MODERATE"),
            ("Sulfonamides", "DRUG", "Anaphylactoid reaction", "SEVERE"),
            ("Peanuts", "FOOD", "Angioedema", "SEVERE"),
            ("Latex", "LATEX", "Contact dermatitis", "MILD"),
        ]

        patients: list[Patient] = []
        for idx, (first, last, gender, bgroup, dob) in enumerate(patient_names):
            hospital = h1 if idx < 17 else h2
            mrn = f"MRN-MC-{idx + 1:04d}" if idx < 17 else f"MRN-NR-{idx - 16:04d}"
            portal_user = users["patient@medicore.local"] if idx == 0 else None
            email = "patient@medicore.local" if idx == 0 else f"{first.lower()}.{last.lower()}.{idx + 1}@patient.medicore.local"

            patient, _ = Patient.objects.update_or_create(
                hospital=hospital,
                mrn=mrn,
                defaults={
                    "user": portal_user,
                    "first_name": first,
                    "last_name": last,
                    "date_of_birth": dob,
                    "gender": gender,
                    "blood_group": bgroup,
                    "phone": f"+91-97100{10000 + idx:05d}",
                    "email": email,
                    "address": f"{20 + idx} Residency Road",
                    "city": hospital.city,
                    "emergency_contact_name": f"Family Contact ({last})",
                    "emergency_contact_phone": f"+91-97200{10000 + idx:05d}",
                    "insurance_member_id": f"INS-{1000 + idx}",
                    "marital_status": "MARRIED" if idx % 2 == 0 else "SINGLE",
                    "occupation": "Software Engineer" if idx % 3 == 0 else "Educator",
                },
            )
            patients.append(patient)

            # EMR: MedicalRecord
            MedicalRecord.objects.get_or_create(
                patient=patient,
                defaults={
                    "hospital": hospital,
                    "record_number": f"EMR-SEED-{idx + 1:04d}",
                    "primary_complaint": "Routine longitudinal health management",
                    "summary": f"Longitudinal EMR for {patient.full_name} ({patient.mrn}).",
                    "past_medical_history": "Hypertension managed on lifestyle and ACE inhibitors" if idx % 2 == 0 else "No prior major surgeries.",
                    "family_history": "History of cardiovascular disease in first-degree relative." if idx % 3 == 0 else "Non-contributory.",
                    "created_by": doctors[0].user,
                },
            )

            # EMR: VitalSign
            is_fever = idx in {2, 4, 10, 18}
            VitalSign.objects.get_or_create(
                patient=patient,
                recorded_at=now - timedelta(days=idx % 7, hours=2),
                defaults={
                    "hospital": hospital,
                    "recorded_by": users["nurse@medicore.local"] if hospital == h1 else users["nurse.north@medicore.local"],
                    "temperature_c": Decimal("38.6") if is_fever else Decimal("36.8"),
                    "heart_rate_bpm": 108 if is_fever else 74 + (idx % 12),
                    "systolic_bp": 146 if idx % 4 == 0 else 120,
                    "diastolic_bp": 92 if idx % 4 == 0 else 78,
                    "respiratory_rate": 22 if is_fever else 16,
                    "spo2_pct": Decimal("91.5") if is_fever else Decimal("98.2"),
                    "weight_kg": Decimal(str(62 + (idx % 20))),
                    "height_cm": Decimal(str(164 + (idx % 14))),
                    "pain_score": 5 if is_fever else 1,
                },
            )

            # EMR: Allergy (for half of patients)
            if idx % 2 == 0:
                allergen, atype, reaction, sev = allergens[idx % len(allergens)]
                Allergy.objects.get_or_create(
                    patient=patient,
                    allergen=allergen,
                    defaults={
                        "hospital": hospital,
                        "allergy_type": atype,
                        "reaction": reaction,
                        "severity": sev,
                        "verified_by": doctors[0].user,
                        "onset_date": today - timedelta(days=365),
                        "status": "ACTIVE",
                    },
                )

            # EMR: Diagnosis
            icd, desc, dstatus = diagnoses_catalog[idx % len(diagnoses_catalog)]
            doc_user = doctors[3].user if hospital == h2 else doctors[idx % 3].user
            Diagnosis.objects.get_or_create(
                patient=patient,
                icd10_code=icd,
                defaults={
                    "hospital": hospital,
                    "doctor": doc_user,
                    "description": desc,
                    "diagnosis_type": "PRIMARY",
                    "status": dstatus,
                    "diagnosed_at": now - timedelta(days=idx % 10),
                    "notes": f"Confirmed clinical diagnosis ({icd}) under ongoing management.",
                },
            )

            # EMR: ClinicalNote
            ClinicalNote.objects.get_or_create(
                patient=patient,
                encounter_ref=f"ENC-SEED-{idx + 1:04d}",
                defaults={
                    "hospital": hospital,
                    "author": doc_user,
                    "note_type": "SOAP",
                    "subjective": f"Patient {patient.full_name} reports steady progress with current regimen.",
                    "objective": "Alert, oriented x3. Cardiopulmonary exam stable.",
                    "assessment": desc,
                    "plan": "Continue pharmacotherapy, follow-up labs, and lifestyle counseling.",
                    "is_signed": True,
                    "signed_at": now - timedelta(days=idx % 5),
                },
            )
        return patients

    def _seed_wards_and_beds(
        self,
        h1: Hospital,
        h2: Hospital,
        departments: dict[str, Department],
    ) -> tuple[dict[str, Ward], list[Bed]]:
        ward_specs = [
            (h1, departments["MC-CENTRAL:CARD"], "WARD-GEN", "General Medical Ward", Ward.WardType.GENERAL, "Floor 2", 4),
            (h1, departments["MC-CENTRAL:CARD"], "WARD-ICU", "Cardiac Intensive Care", Ward.WardType.ICU, "Floor 3", 4),
            (h1, departments["MC-CENTRAL:ORTH"], "WARD-SURG", "Surgical Recovery Ward", Ward.WardType.SURGICAL, "Floor 2", 4),
            (h1, departments["MC-CENTRAL:PEDI"], "WARD-PEDI", "Pediatric Ward", Ward.WardType.NICU, "Floor 2", 4),
            (h2, departments["MC-NORTH:ONCO"], "NW-GEN", "Northside Oncology Ward", Ward.WardType.GENERAL, "Floor 3", 4),
            (h2, departments["MC-NORTH:CARD"], "NW-ICU", "Northside ICU", Ward.WardType.ICU, "Floor 2", 4),
        ]
        wards: dict[str, Ward] = {}
        beds: list[Bed] = []
        occupied_indices = {0, 1, 4, 5, 8, 9, 12, 16, 17, 20}
        cleaning_indices = {2, 18}
        maint_indices = {13}

        bed_counter = 0
        for hospital, dept, code, name, wtype, floor, count in ward_specs:
            ward, _ = Ward.objects.update_or_create(
                hospital=hospital,
                code=code,
                defaults={
                    "department": dept,
                    "name": name,
                    "ward_type": wtype,
                    "floor": floor,
                    "total_beds": count,
                    "gender_policy": Ward.GenderPolicy.ANY,
                },
            )
            wards[f"{hospital.code}:{code}"] = ward
            for b_num in range(1, count + 1):
                if bed_counter in occupied_indices:
                    b_status = Bed.Status.OCCUPIED
                elif bed_counter in cleaning_indices:
                    b_status = Bed.Status.CLEANING
                elif bed_counter in maint_indices:
                    b_status = Bed.Status.MAINTENANCE
                else:
                    b_status = Bed.Status.AVAILABLE

                b_type = Bed.BedType.ICU if wtype in {Ward.WardType.ICU, Ward.WardType.NICU} else Bed.BedType.STANDARD
                rate = Decimal("8500.00") if b_type == Bed.BedType.ICU else Decimal("3200.00")
                bed, _ = Bed.objects.update_or_create(
                    ward=ward,
                    bed_number=f"{code}-B{b_num:02d}",
                    defaults={
                        "hospital": hospital,
                        "bed_type": b_type,
                        "status": b_status,
                        "daily_rate": rate,
                        "features_json": {"oxygen": True, "monitor": b_type == Bed.BedType.ICU},
                    },
                )
                beds.append(bed)
                bed_counter += 1
        return wards, beds

    def _seed_ipd_and_nursing(
        self,
        h1: Hospital,
        h2: Hospital,
        departments: dict[str, Department],
        doctors: list[Doctor],
        patients: list[Patient],
        wards: dict[str, Ward],
        beds: list[Bed],
        users: dict[str, User],
        now,
    ) -> list[IPDAdmission]:
        occupied_beds = [b for b in beds if b.status == Bed.Status.OCCUPIED]
        admissions: list[IPDAdmission] = []

        # Create active admissions for occupied beds (first 7 in MC-CENTRAL, last 3 in MC-NORTH)
        for idx, bed in enumerate(occupied_beds):
            hospital = bed.hospital
            patient = patients[idx] if hospital == h1 else patients[17 + (idx % 8)]
            doc = doctors[idx % 3] if hospital == h1 else doctors[3]
            dept = bed.ward.department
            adm_num = f"IPD-SEED-{idx + 1:04d}"
            adm_status = "CRITICAL" if bed.ward.ward_type == Ward.WardType.ICU and idx % 2 == 0 else "ADMITTED"
            admitted_at = now - timedelta(days=(idx % 8) + 1)

            adm, _ = IPDAdmission.objects.update_or_create(
                admission_number=adm_num,
                defaults={
                    "hospital": hospital,
                    "patient": patient,
                    "attending_doctor": doc,
                    "department": dept,
                    "ward": bed.ward,
                    "bed": bed,
                    "admission_type": "EMERGENCY" if idx % 3 == 0 else "ELECTIVE",
                    "admission_reason": "Inpatient monitoring and targeted therapy",
                    "admitted_at": admitted_at,
                    "expected_discharge_at": now + timedelta(days=3),
                    "status": adm_status,
                },
            )
            admissions.append(adm)

            BedAllocation.objects.get_or_create(
                bed=bed,
                patient=patient,
                is_current=True,
                defaults={
                    "hospital": hospital,
                    "admission": adm,
                    "allocated_by": users["nurse@medicore.local"] if hospital == h1 else users["nurse.north@medicore.local"],
                    "allocated_at": admitted_at,
                },
            )

            IPDRoundNote.objects.get_or_create(
                admission=adm,
                clinical_status="Hemodynamically stable" if adm_status != "CRITICAL" else "Close ICU observation",
                defaults={
                    "hospital": hospital,
                    "doctor": doc,
                    "round_datetime": now - timedelta(hours=6),
                    "observations": "Responded well to IV therapy; vitals trending toward baseline.",
                    "orders_summary": "Continue IV fluids, repeat CBC and CMP in AM.",
                },
            )

            nurse_user = users["nurse@medicore.local"] if hospital == h1 else users["nurse.north@medicore.local"]
            NursingCarePlan.objects.get_or_create(
                patient=patient,
                admission=adm,
                defaults={
                    "hospital": hospital,
                    "nurse": nurse_user,
                    "care_diagnosis": "Risk for fluid imbalance and acute discomfort",
                    "goals": "Maintain SpO2 >= 95% and pain score <= 3/10",
                    "interventions": "Q4H vitals monitoring, scheduled MAR administration, fall precautions.",
                    "status": NursingCarePlan.Status.ACTIVE,
                },
            )

            MedicationAdministration.objects.get_or_create(
                patient=patient,
                admission=adm,
                medicine_name="Ceftriaxone 1g IV",
                defaults={
                    "hospital": hospital,
                    "dose": "1g",
                    "route": MedicationAdministration.Route.IV,
                    "scheduled_time": now - timedelta(hours=4),
                    "administered_time": now - timedelta(hours=3, minutes=50),
                    "administered_by": nurse_user,
                    "status": MedicationAdministration.Status.ADMINISTERED,
                    "notes": "Tolerated well without infusion reaction.",
                },
            )

        # Seed 4 historical discharged IPD admissions with DischargeSummaries across last 10 days
        available_beds = [b for b in beds if b.status == Bed.Status.AVAILABLE]
        for d_idx in range(4):
            patient = patients[10 + d_idx]
            hospital = patient.hospital
            doc = doctors[d_idx % 3] if hospital == h1 else doctors[3]
            dept = departments["MC-CENTRAL:CARD"] if hospital == h1 else departments["MC-NORTH:ONCO"]
            admitted_at = now - timedelta(days=11 - d_idx)
            discharged_at = now - timedelta(days=7 - d_idx)
            adm, _ = IPDAdmission.objects.update_or_create(
                admission_number=f"IPD-SEED-HIST-{d_idx + 1:02d}",
                defaults={
                    "hospital": hospital,
                    "patient": patient,
                    "attending_doctor": doc,
                    "department": dept,
                    "ward": available_beds[d_idx].ward if d_idx < len(available_beds) else None,
                    "bed": None,
                    "admission_type": "ELECTIVE",
                    "admission_reason": "Post-procedure inpatient recovery",
                    "admitted_at": admitted_at,
                    "actual_discharge_at": discharged_at,
                    "status": "DISCHARGED",
                },
            )
            DischargeSummary.objects.update_or_create(
                admission=adm,
                defaults={
                    "hospital": hospital,
                    "patient": patient,
                    "prepared_by": doc.user,
                    "discharge_disposition": "HOME",
                    "final_diagnosis": "Resolved acute exacerbation; stable for outpatient follow-up.",
                    "hospital_course": "Uneventful inpatient recovery over 4 days with progressive ambulation.",
                    "discharge_medications_summary": "Atorvastatin 20mg HS, Metformin 500mg BID",
                    "follow_up_instructions": "Follow up in Cardiology OPD in 7 days.",
                    "discharge_datetime": discharged_at,
                    "is_finalized": True,
                },
            )

        # Nursing Shift Handovers
        for w_key, ward in list(wards.items())[:3]:
            nurse_user = users["nurse@medicore.local"] if ward.hospital == h1 else users["nurse.north@medicore.local"]
            NursingShiftHandover.objects.get_or_create(
                ward=ward,
                shift_date=timezone.localdate(),
                shift_type=NursingShiftHandover.ShiftType.MORNING,
                defaults={
                    "hospital": ward.hospital,
                    "outgoing_nurse": nurse_user,
                    "incoming_nurse": nurse_user,
                    "patient_summary_json": {"occupied_beds": ward.beds.filter(status=Bed.Status.OCCUPIED).count()},
                    "critical_alerts": "Monitor ICU bed #1 respiratory rate closely.",
                    "acknowledged_at": now - timedelta(hours=1),
                },
            )
        return admissions

    def _seed_appointments_and_opd(
        self,
        h1: Hospital,
        h2: Hospital,
        departments: dict[str, Department],
        doctors: list[Doctor],
        patients: list[Patient],
        now,
        today: date,
    ) -> None:
        statuses = [
            "COMPLETED",
            "COMPLETED",
            "CHECKED_IN",
            "IN_PROGRESS",
            "SCHEDULED",
            "SCHEDULED",
            "NO_SHOW",
            "CANCELLED",
        ]
        for idx in range(18):
            patient = patients[idx % len(patients)]
            hospital = patient.hospital
            doc = doctors[idx % 3] if hospital == h1 else doctors[3]
            dept = doc.department
            day_offset = (idx % 12) - 8  # spans past 8 days to +3 days
            sched_date = today + timedelta(days=day_offset)
            sched_time = time(9 + (idx % 7), (idx % 2) * 30)
            st = "SCHEDULED" if day_offset > 0 else statuses[idx % len(statuses)]
            apt_num = f"APT-SEED-{idx + 1:04d}"

            appt, _ = Appointment.objects.update_or_create(
                appointment_number=apt_num,
                defaults={
                    "hospital": hospital,
                    "patient": patient,
                    "doctor": doc,
                    "department": dept,
                    "scheduled_date": sched_date,
                    "scheduled_time": sched_time,
                    "duration_minutes": 15,
                    "visit_type": "FOLLOW_UP" if idx % 3 == 0 else "CONSULTATION",
                    "status": st,
                    "reason": "Specialist consultation and medication review",
                    "noshow_risk_score": round(0.12 + (idx % 5) * 0.14, 2),
                    "checked_in_at": now - timedelta(hours=2) if st in {"CHECKED_IN", "IN_PROGRESS", "COMPLETED"} else None,
                },
            )
            if st in {"CHECKED_IN", "IN_PROGRESS", "COMPLETED"}:
                q_status = (
                    "DONE" if st == "COMPLETED" else ("IN_CONSULTATION" if st == "IN_PROGRESS" else "WAITING")
                )
                AppointmentQueue.objects.update_or_create(
                    appointment=appt,
                    defaults={
                        "hospital": hospital,
                        "token_number": 100 + idx,
                        "queue_status": q_status,
                        "priority_score": float(5 - (idx % 4)),
                    },
                )

            if st in {"COMPLETED", "IN_PROGRESS"}:
                opd_num = f"OPD-SEED-{idx + 1:04d}"
                opd, _ = OPDVisit.objects.update_or_create(
                    visit_number=opd_num,
                    defaults={
                        "hospital": hospital,
                        "patient": patient,
                        "doctor": doc,
                        "department": dept,
                        "appointment": appt,
                        "chief_complaint": "Chest tightness on exertion" if idx % 2 == 0 else "Follow-up lab review",
                        "symptoms": "Mild fatigue, intermittent dizziness",
                        "clinical_findings": "BP mildly elevated, heart sounds normal.",
                        "treatment_plan": "Adjust antihypertensive dose and repeat lipid panel.",
                        "follow_up_date": today + timedelta(days=14),
                        "status": "COMPLETED" if st == "COMPLETED" else "IN_CONSULTATION",
                        "consultation_started_at": now - timedelta(days=max(0, -day_offset), hours=3),
                        "consultation_ended_at": (now - timedelta(days=max(0, -day_offset), hours=2)) if st == "COMPLETED" else None,
                    },
                )
                if day_offset < 0:
                    OPDVisit.objects.filter(pk=opd.pk).update(
                        created_at=now - timedelta(days=-day_offset)
                    )

        # Extra walk-in OPD visits across the last 13 days for rich trend data
        for d_off in range(13):
            patient = patients[(d_off + 3) % 17]
            doc = doctors[d_off % 3]
            opd_num = f"OPD-WALK-{d_off + 1:04d}"
            opd, _ = OPDVisit.objects.update_or_create(
                visit_number=opd_num,
                defaults={
                    "hospital": h1,
                    "patient": patient,
                    "doctor": doc,
                    "department": doc.department,
                    "chief_complaint": "Acute seasonal upper respiratory symptoms",
                    "status": "COMPLETED",
                },
            )
            OPDVisit.objects.filter(pk=opd.pk).update(created_at=now - timedelta(days=d_off))

    def _seed_emergency(
        self,
        h1: Hospital,
        h2: Hospital,
        doctors: list[Doctor],
        patients: list[Patient],
        users: dict[str, User],
        now,
    ) -> None:
        complaints = [
            ("Acute substernal chest pain", 1, "IN_TREATMENT", "AMBULANCE"),
            ("High-grade fever with chills", 2, "TRIAGED", "WALK_IN"),
            ("Road traffic accident - forearm fracture", 2, "ADMITTED", "AMBULANCE"),
            ("Severe migraine and photophobia", 3, "DISCHARGED", "WALK_IN"),
            ("Asthma exacerbation with wheezing", 2, "IN_TREATMENT", "AMBULANCE"),
            ("Laceration requiring suturing", 4, "DISCHARGED", "WALK_IN"),
        ]
        for idx, (complaint, esi, st, mode) in enumerate(complaints):
            hospital = h1 if idx < 4 else h2
            patient = patients[idx] if hospital == h1 else patients[17 + idx]
            doc = doctors[0] if hospital == h1 else doctors[3]
            nurse = users["nurse@medicore.local"] if hospital == h1 else users["nurse.north@medicore.local"]
            er, _ = EmergencyVisit.objects.update_or_create(
                er_number=f"ER-SEED-{idx + 1:04d}",
                defaults={
                    "hospital": hospital,
                    "patient": patient,
                    "arrival_mode": mode,
                    "arrival_time": now - timedelta(days=idx % 5, hours=idx + 1),
                    "chief_complaint": complaint,
                    "assigned_doctor": doc,
                    "status": st,
                },
            )
            TriageAssessment.objects.get_or_create(
                emergency_visit=er,
                defaults={
                    "hospital": hospital,
                    "triaged_by": nurse,
                    "esi_level": esi,
                    "pain_score": 8 if esi <= 2 else 4,
                    "vital_snapshot_json": {"hr": 104 if esi <= 2 else 82, "spo2": 93 if esi <= 2 else 98},
                    "red_flags": "Immediate physician assessment required." if esi <= 2 else "",
                    "triage_notes": f"Triaged as ESI-{esi}.",
                },
            )

    def _seed_pharmacy(
        self,
        h1: Hospital,
        h2: Hospital,
        doctors: list[Doctor],
        patients: list[Patient],
        users: dict[str, User],
        ipd_admissions: list[IPDAdmission],
        now,
        today: date,
    ) -> None:
        med_specs = [
            (h1, "MED-AMOX-500", "Amoxicillin 500mg", "Amoxicillin", "Antibiotic", "CAPSULE", "500mg", Decimal("18.50"), 50, 240, 180),
            (h1, "MED-PARA-650", "Paracetamol 650mg", "Acetaminophen", "Analgesic", "TABLET", "650mg", Decimal("5.00"), 100, 500, 120),
            (h1, "MED-METF-500", "Metformin 500mg", "Metformin HCl", "Endocrinology", "TABLET", "500mg", Decimal("8.20"), 80, 60, 90),  # low stock!
            (h1, "MED-ATOR-20", "Atorvastatin 20mg", "Atorvastatin", "Cardiology", "TABLET", "20mg", Decimal("22.00"), 40, 180, 20),  # expiring soon!
            (h1, "MED-SALB-INH", "Salbutamol Inhaler", "Albuterol", "Respiratory", "INHALER", "100mcg", Decimal("145.00"), 25, 18, 200),  # low stock!
            (h1, "MED-CEFT-1G", "Ceftriaxone 1g Vial", "Ceftriaxone", "Antibiotic", "INJECTION", "1g", Decimal("120.00"), 30, 95, 250),
            (h2, "MED-ONDA-4", "Ondansetron 4mg", "Ondansetron", "Antiemetic", "TABLET", "4mg", Decimal("16.00"), 40, 140, 150),
            (h2, "MED-DEXA-4", "Dexamethasone 4mg", "Dexamethasone", "Corticosteroid", "INJECTION", "4mg", Decimal("32.00"), 30, 25, 25),  # low stock & expiring!
        ]
        medicines: dict[str, Medicine] = {}
        for hospital, sku, name, generic, cat, form, strength, price, reorder, qty, exp_days in med_specs:
            med, _ = Medicine.objects.update_or_create(
                hospital=hospital,
                sku=sku,
                defaults={
                    "name": name,
                    "generic_name": generic,
                    "category": cat,
                    "dosage_form": form,
                    "strength": strength,
                    "unit_price": price,
                    "reorder_level": reorder,
                    "manufacturer": "MediCore Pharma Labs",
                    "requires_prescription": True,
                },
            )
            MedicineBatch.objects.update_or_create(
                hospital=hospital,
                medicine=med,
                batch_number=f"BATCH-{sku}-01",
                defaults={
                    "quantity_received": qty,
                    "quantity_remaining": qty,
                    "expiry_date": today + timedelta(days=exp_days),
                    "cost_price": (price * Decimal("0.65")).quantize(Decimal("0.01")),
                    "supplier_name": "MedSupply India Pvt Ltd",
                },
            )
            medicines[f"{hospital.code}:{sku}"] = med

        rx_specs = [
            ("RX-SEED-0001", h1, patients[0], doctors[0], "DISPENSED", medicines["MC-CENTRAL:MED-ATOR-20"], 30),
            ("RX-SEED-0002", h1, patients[1], doctors[1], "PENDING", medicines["MC-CENTRAL:MED-PARA-650"], 20),
            ("RX-SEED-0003", h1, patients[2], doctors[0], "PENDING", medicines["MC-CENTRAL:MED-METF-500"], 30),
            ("RX-SEED-0004", h2, patients[17], doctors[3], "DISPENSED", medicines["MC-NORTH:MED-ONDA-4"], 15),
        ]
        for rx_num, hospital, patient, doc, st, med, qty in rx_specs:
            rx, _ = Prescription.objects.update_or_create(
                prescription_number=rx_num,
                defaults={
                    "hospital": hospital,
                    "patient": patient,
                    "doctor": doc,
                    "ipd_admission": ipd_admissions[0] if hospital == h1 and ipd_admissions else None,
                    "status": st,
                    "notes": "Take after meals as directed.",
                    "prescribed_at": now - timedelta(days=1),
                },
            )
            PrescriptionItem.objects.get_or_create(
                prescription=rx,
                medicine=med,
                defaults={
                    "hospital": hospital,
                    "dosage": med.strength or "1 tab",
                    "frequency": "BID",
                    "duration_days": 15,
                    "quantity_prescribed": qty,
                    "quantity_dispensed": qty if st == "DISPENSED" else 0,
                },
            )
            if st == "DISPENSED":
                PharmacyDispense.objects.get_or_create(
                    prescription=rx,
                    defaults={
                        "hospital": hospital,
                        "dispensed_by": users["pharmacist@medicore.local"],
                        "total_amount": med.unit_price * qty,
                        "counseling_notes": "Counseled patient on adherence and side effects.",
                    },
                )

    def _seed_laboratory(self, h1: Hospital, h2: Hospital, patients: list[Patient], users: dict[str, User], now) -> None:
        catalog_specs = [
            (h1, "CBC", "Complete Blood Count", "HEMATOLOGY", "Whole Blood (EDTA)", "4.0 - 11.0 x10^9/L", "x10^9/L", Decimal("450.00"), 4),
            (h1, "CMP", "Comprehensive Metabolic Panel", "BIOCHEMISTRY", "Serum", "70 - 100 mg/dL", "mg/dL", Decimal("850.00"), 6),
            (h1, "HBA1C", "Glycated Hemoglobin (HbA1c)", "BIOCHEMISTRY", "Whole Blood", "4.0 - 5.6 %", "%", Decimal("650.00"), 8),
            (h1, "TROP", "High-Sensitivity Troponin I", "SEROLOGY", "Serum", "< 14 ng/L", "ng/L", Decimal("1400.00"), 2),
            (h2, "LIPID", "Lipid Profile", "BIOCHEMISTRY", "Fasting Serum", "< 200 mg/dL", "mg/dL", Decimal("750.00"), 6),
            (h2, "CBC", "Complete Blood Count", "HEMATOLOGY", "Whole Blood", "4.0 - 11.0 x10^9/L", "x10^9/L", Decimal("450.00"), 4),
        ]
        tests = {}
        for hospital, code, name, cat, sample, rng, unit, price, tat in catalog_specs:
            t, _ = LabTestCatalog.objects.update_or_create(
                hospital=hospital,
                code=code,
                defaults={
                    "name": name,
                    "category": cat,
                    "sample_type": sample,
                    "normal_range_text": rng,
                    "unit": unit,
                    "price": price,
                    "turnaround_hours": tat,
                },
            )
            tests[f"{hospital.code}:{code}"] = t

        order_specs = [
            ("LAB-SEED-0001", h1, patients[0], tests["MC-CENTRAL:HBA1C"], "ROUTINE", "VERIFIED", "6.8", True),
            ("LAB-SEED-0002", h1, patients[2], tests["MC-CENTRAL:TROP"], "STAT", "COMPLETED", "42.5", True),
            ("LAB-SEED-0003", h1, patients[3], tests["MC-CENTRAL:CBC"], "ROUTINE", "IN_PROGRESS", None, False),
            ("LAB-SEED-0004", h1, patients[4], tests["MC-CENTRAL:CMP"], "URGENT", "ORDERED", None, False),
            ("LAB-SEED-0005", h2, patients[17], tests["MC-NORTH:LIPID"], "ROUTINE", "VERIFIED", "182", False),
        ]
        for ord_num, hospital, patient, test, prio, st, val, abnormal in order_specs:
            order, _ = LabOrder.objects.update_or_create(
                order_number=ord_num,
                defaults={
                    "hospital": hospital,
                    "patient": patient,
                    "ordered_by": users["doctor@medicore.local"] if hospital == h1 else users["dr.nair@medicore.local"],
                    "test": test,
                    "priority": prio,
                    "status": st,
                    "sample_barcode": f"BAR-{ord_num}",
                    "sample_collected_at": now - timedelta(hours=5) if st != "ORDERED" else None,
                    "completed_at": now - timedelta(hours=1) if val is not None else None,
                },
            )
            if val is not None:
                LabResult.objects.update_or_create(
                    lab_order=order,
                    defaults={
                        "hospital": hospital,
                        "result_value": val,
                        "reference_range": test.normal_range_text,
                        "unit": test.unit,
                        "is_abnormal": abnormal,
                        "interpretation": "Elevated above reference interval; correlate clinically." if abnormal else "Within normal reference limits.",
                        "verified_by": users["lab@medicore.local"],
                        "verified_at": now - timedelta(minutes=30),
                    },
                )

    def _seed_radiology(self, h1: Hospital, h2: Hospital, patients: list[Patient], users: dict[str, User], now) -> None:
        rad_specs = [
            ("RAD-SEED-0001", h1, patients[0], "XRAY", "Chest PA", "STAT", "REPORTED", "Mild cardiomegaly; clear lung fields.", False),
            ("RAD-SEED-0002", h1, patients[2], "CT", "Brain Non-Contrast", "URGENT", "REPORTED", "Small acute lacunar infarct in left basal ganglia.", True),
            ("RAD-SEED-0003", h1, patients[5], "MRI", "Lumbar Spine", "ROUTINE", "SCHEDULED", None, False),
            ("RAD-SEED-0004", h2, patients[17], "ULTRASOUND", "Abdomen & Pelvis", "ROUTINE", "ORDERED", None, False),
        ]
        for ord_num, hospital, patient, mod, body, prio, st, findings, critical in rad_specs:
            order, _ = RadiologyOrder.objects.update_or_create(
                order_number=ord_num,
                defaults={
                    "hospital": hospital,
                    "patient": patient,
                    "ordered_by": users["doctor@medicore.local"] if hospital == h1 else users["dr.nair@medicore.local"],
                    "modality": mod,
                    "body_part": body,
                    "clinical_indication": f"Diagnostic {mod} evaluation for {body}",
                    "priority": prio,
                    "status": st,
                    "scheduled_at": now + timedelta(hours=4),
                },
            )
            if findings:
                ImagingRecord.objects.update_or_create(
                    radiology_order=order,
                    defaults={
                        "hospital": hospital,
                        "performed_by": users["lab@medicore.local"],
                        "radiologist": users["doctor@medicore.local"],
                        "findings": findings,
                        "impression": findings,
                        "report_generated_at": now - timedelta(hours=1),
                        "is_critical": critical,
                    },
                )

    def _seed_billing_and_insurance(
        self,
        h1: Hospital,
        h2: Hospital,
        patients: list[Patient],
        users: dict[str, User],
        now,
        today: date,
    ) -> list[Invoice]:
        # Insurance Providers
        prov1, _ = InsuranceProvider.objects.update_or_create(
            hospital=h1,
            code="STAR-HLT",
            defaults={"name": "Star Health & Allied Insurance", "payer_type": "PRIVATE", "contact_email": "claims@starhealth.example"},
        )
        prov2, _ = InsuranceProvider.objects.update_or_create(
            hospital=h1,
            code="PMJAY-GOV",
            defaults={"name": "Ayushman Bharat PM-JAY", "payer_type": "GOVERNMENT", "contact_email": "tpa@pmjay.example"},
        )
        prov3, _ = InsuranceProvider.objects.update_or_create(
            hospital=h2,
            code="HDFC-ERGO",
            defaults={"name": "HDFC ERGO Health TPA", "payer_type": "CORPORATE", "contact_email": "claims@hdfcergo.example"},
        )

        policies = []
        for idx in range(8):
            patient = patients[idx] if idx < 5 else patients[17 + (idx - 5)]
            prov = prov3 if patient.hospital == h2 else (prov1 if idx % 2 == 0 else prov2)
            pol, _ = InsurancePolicy.objects.update_or_create(
                hospital=patient.hospital,
                provider=prov,
                policy_number=f"POL-2026-{1000 + idx}",
                defaults={
                    "patient": patient,
                    "group_number": "GRP-CORP-2026",
                    "coverage_limit": Decimal("500000.00"),
                    "deductible": Decimal("5000.00"),
                    "valid_from": today - timedelta(days=120),
                    "valid_to": today + timedelta(days=245),
                    "status": "ACTIVE",
                },
            )
            policies.append(pol)

        # Invoices across last 6 months for revenue_vs_collections chart
        inv_specs = [
            ("INV-SEED-0001", h1, patients[0], "OPD", "PAID", Decimal("1850.00"), Decimal("1850.00"), 0, "CARD"),
            ("INV-SEED-0002", h1, patients[1], "IPD", "PARTIALLY_PAID", Decimal("28500.00"), Decimal("15000.00"), 10, "UPI"),
            ("INV-SEED-0003", h1, patients[2], "ER", "OVERDUE", Decimal("14200.00"), Decimal("0.00"), 25, None),
            ("INV-SEED-0004", h1, patients[3], "SURGERY", "PAID", Decimal("64000.00"), Decimal("64000.00"), 35, "INSURANCE"),
            ("INV-SEED-0005", h1, patients[4], "IPD", "PAID", Decimal("41000.00"), Decimal("41000.00"), 65, "BANK_TRANSFER"),
            ("INV-SEED-0006", h1, patients[5], "LAB", "PAID", Decimal("3200.00"), Decimal("3200.00"), 95, "UPI"),
            ("INV-SEED-0007", h1, patients[6], "OPD", "PAID", Decimal("2500.00"), Decimal("2500.00"), 125, "CARD"),
            ("INV-SEED-0008", h1, patients[7], "IPD", "PAID", Decimal("52000.00"), Decimal("52000.00"), 155, "INSURANCE"),
            ("INV-SEED-0009", h2, patients[17], "IPD", "PAID", Decimal("36000.00"), Decimal("36000.00"), 5, "CARD"),
            ("INV-SEED-0010", h2, patients[18], "RADIOLOGY", "ISSUED", Decimal("9500.00"), Decimal("0.00"), 2, None),
        ]
        invoices: list[Invoice] = []
        for idx, (inv_num, hospital, patient, enc_type, st, amt, paid, days_ago, pay_method) in enumerate(inv_specs):
            inv_dt = now - timedelta(days=days_ago)
            inv, _ = Invoice.objects.get_or_create(
                invoice_number=inv_num,
                defaults={
                    "hospital": hospital,
                    "patient": patient,
                    "encounter_type": enc_type,
                    "encounter_ref": f"{enc_type}-SEED-{idx + 1}",
                    "discount_amount": Decimal("0.00"),
                    "tax_amount": Decimal("0.00"),
                    "status": st,
                    "due_date": (inv_dt + timedelta(days=15)).date(),
                },
            )
            InvoiceLineItem.objects.get_or_create(
                invoice=inv,
                service_type=enc_type,
                description=f"{enc_type} Clinical Care & Services",
                defaults={
                    "hospital": hospital,
                    "quantity": Decimal("1.00"),
                    "unit_price": amt,
                },
            )
            inv.refresh_from_db()
            inv.paid_amount = paid
            inv.status = st
            inv.save(update_fields=["paid_amount", "status", "updated_at"])
            Invoice.objects.filter(pk=inv.pk).update(created_at=inv_dt)
            invoices.append(inv)

            if paid > 0 and pay_method:
                Payment.objects.update_or_create(
                    payment_number=f"PAY-SEED-{idx + 1:04d}",
                    defaults={
                        "hospital": hospital,
                        "invoice": inv,
                        "patient": patient,
                        "amount": paid,
                        "payment_method": pay_method,
                        "transaction_ref": f"TXN-{inv_num}",
                        "received_by": users["accountant@medicore.local"],
                        "paid_at": inv_dt + timedelta(hours=2),
                        "status": "COMPLETED",
                    },
                )

        # Insurance Claims
        claim_specs = [
            ("CLM-SEED-0001", policies[0], invoices[1], Decimal("15000.00"), Decimal("0.00"), "UNDER_REVIEW"),
            ("CLM-SEED-0002", policies[1], invoices[3], Decimal("64000.00"), Decimal("64000.00"), "SETTLED"),
            ("CLM-SEED-0003", policies[2], invoices[4], Decimal("41000.00"), Decimal("39000.00"), "APPROVED"),
            ("CLM-SEED-0004", policies[5], invoices[8], Decimal("36000.00"), Decimal("36000.00"), "SETTLED"),
        ]
        for clm_num, pol, inv, claimed, approved, st in claim_specs:
            InsuranceClaim.objects.update_or_create(
                claim_number=clm_num,
                defaults={
                    "hospital": inv.hospital,
                    "policy": pol,
                    "invoice": inv,
                    "claimed_amount": claimed,
                    "approved_amount": approved,
                    "status": st,
                    "submitted_at": now - timedelta(days=4),
                    "adjudicated_at": now - timedelta(days=1) if st in {"SETTLED", "APPROVED"} else None,
                },
            )
        return invoices

    def _seed_inventory(self, h1: Hospital, h2: Hospital, users: dict[str, User], today: date) -> None:
        sup1, _ = Supplier.objects.update_or_create(
            hospital=h1,
            code="SUP-MEDTECH",
            defaults={
                "name": "Apex MedTech Distributors",
                "contact_person": "Rakesh Malhotra",
                "email": "orders@apexmedtech.example",
                "phone": "+91-80-5550-0100",
                "rating": Decimal("4.75"),
            },
        )
        sup2, _ = Supplier.objects.update_or_create(
            hospital=h2,
            code="SUP-STERILE",
            defaults={
                "name": "SterileCare Surgical Supplies",
                "contact_person": "Anita Rao",
                "email": "supply@sterilecare.example",
                "phone": "+91-40-5550-0200",
                "rating": Decimal("4.60"),
            },
        )

        item_specs = [
            (h1, "INV-GLV-M", "Nitrile Examination Gloves (Box/100)", "CONSUMABLE", "BOX", Decimal("45.00"), Decimal("50.00"), Decimal("350.00"), "Central Store A1"),
            (h1, "INV-SYR-5ML", "Disposable Syringes 5mL", "CONSUMABLE", "BOX", Decimal("180.00"), Decimal("40.00"), Decimal("220.00"), "Central Store A2"),
            (h1, "INV-SUT-30", "Absorbable Surgical Sutures 3-0", "SURGICAL", "PACK", Decimal("22.00"), Decimal("25.00"), Decimal("1450.00"), "OT Store B1"),
            (h1, "INV-MASK-N95", "N95 Respirator Masks", "CONSUMABLE", "BOX", Decimal("120.00"), Decimal("30.00"), Decimal("600.00"), "Central Store A3"),
            (h2, "INV-IV-CATH", "IV Cannula 20G", "SURGICAL", "BOX", Decimal("18.00"), Decimal("25.00"), Decimal("890.00"), "North Store C1"),
            (h2, "INV-LINEN-01", "Sterile Surgical Drape Set", "LINEN", "SET", Decimal("60.00"), Decimal("15.00"), Decimal("750.00"), "North Store C2"),
        ]
        items = []
        for hospital, sku, name, cat, unit, stock, reorder, cost, loc in item_specs:
            item, _ = InventoryItem.objects.update_or_create(
                hospital=hospital,
                sku=sku,
                defaults={
                    "name": name,
                    "category": cat,
                    "unit": unit,
                    "current_stock": stock,
                    "reorder_level": reorder,
                    "unit_cost": cost,
                    "location": loc,
                },
            )
            items.append(item)

        po1, _ = PurchaseOrder.objects.update_or_create(
            po_number="PO-SEED-0001",
            defaults={
                "hospital": h1,
                "supplier": sup1,
                "created_by": users["pharmacist@medicore.local"],
                "approved_by": users["admin@medicore.local"],
                "status": "APPROVED",
                "expected_delivery_date": today + timedelta(days=3),
            },
        )
        PurchaseOrderItem.objects.get_or_create(
            purchase_order=po1,
            item=items[0],
            defaults={
                "hospital": h1,
                "quantity_ordered": Decimal("100.00"),
                "quantity_received": Decimal("0.00"),
                "unit_cost": items[0].unit_cost,
            },
        )
        po2, _ = PurchaseOrder.objects.update_or_create(
            po_number="PO-SEED-0002",
            defaults={
                "hospital": h2,
                "supplier": sup2,
                "created_by": users["admin.north@medicore.local"],
                "approved_by": users["admin.north@medicore.local"],
                "status": "RECEIVED",
                "expected_delivery_date": today - timedelta(days=2),
            },
        )
        PurchaseOrderItem.objects.get_or_create(
            purchase_order=po2,
            item=items[4],
            defaults={
                "hospital": h2,
                "quantity_ordered": Decimal("40.00"),
                "quantity_received": Decimal("40.00"),
                "unit_cost": items[4].unit_cost,
            },
        )

        StockTransaction.objects.get_or_create(
            hospital=h1,
            item=items[1],
            reference_number="STK-SEED-0001",
            defaults={
                "transaction_type": "IN",
                "quantity": Decimal("50.00"),
                "performed_by": users["pharmacist@medicore.local"],
                "notes": "Quarterly replenishment receipt",
            },
        )

    def _seed_hr(
        self,
        h1: Hospital,
        h2: Hospital,
        departments: dict[str, Department],
        users: dict[str, User],
        today: date,
        now,
    ) -> None:
        staff_specs = [
            ("admin@medicore.local", h1, departments["MC-CENTRAL:CARD"], "STF-MC-001", "Hospital Director", Decimal("185000.00")),
            ("doctor@medicore.local", h1, departments["MC-CENTRAL:CARD"], "STF-MC-002", "Senior Cardiologist", Decimal("240000.00")),
            ("nurse@medicore.local", h1, departments["MC-CENTRAL:CARD"], "STF-MC-003", "Charge Nurse", Decimal("68000.00")),
            ("reception@medicore.local", h1, departments["MC-CENTRAL:EMER"], "STF-MC-004", "Front Desk Lead", Decimal("42000.00")),
            ("pharmacist@medicore.local", h1, departments["MC-CENTRAL:PHAR"], "STF-MC-005", "Chief Pharmacist", Decimal("82000.00")),
            ("lab@medicore.local", h1, departments["MC-CENTRAL:LAB"], "STF-MC-006", "Senior Lab Technologist", Decimal("64000.00")),
            ("accountant@medicore.local", h1, departments["MC-CENTRAL:CARD"], "STF-MC-007", "Finance Controller", Decimal("95000.00")),
            ("hr@medicore.local", h1, departments["MC-CENTRAL:CARD"], "STF-MC-008", "HR Manager", Decimal("92000.00")),
            ("dr.nair@medicore.local", h2, departments["MC-NORTH:ONCO"], "STF-NR-001", "Consultant Oncologist", Decimal("230000.00")),
            ("nurse.north@medicore.local", h2, departments["MC-NORTH:CARD"], "STF-NR-002", "ICU Staff Nurse", Decimal("65000.00")),
        ]
        profiles: list[StaffProfile] = []
        for email, hospital, dept, code, desig, salary in staff_specs:
            user = users[email]
            profile, _ = StaffProfile.objects.update_or_create(
                user=user,
                defaults={
                    "hospital": hospital,
                    "department": dept,
                    "employee_code": code,
                    "designation": desig,
                    "employment_type": "FULL_TIME",
                    "join_date": date(2023, 3, 1),
                    "base_salary": salary,
                    "emergency_contact": "+91-98111-00000",
                },
            )
            profiles.append(profile)

            ShiftSchedule.objects.get_or_create(
                staff=profile,
                shift_date=today,
                shift_name="MORNING",
                defaults={
                    "hospital": hospital,
                    "start_time": time(8, 0),
                    "end_time": time(16, 0),
                    "ward_or_dept": dept.name,
                },
            )
            AttendanceRecord.objects.update_or_create(
                staff=profile,
                date=today,
                defaults={
                    "hospital": hospital,
                    "check_in": now.replace(hour=8, minute=5, second=0, microsecond=0),
                    "status": "PRESENT",
                    "hours_worked": Decimal("8.00"),
                },
            )

        # Payroll Run for previous month at MC-CENTRAL
        prev_month_date = today.replace(day=1) - timedelta(days=1)
        h1_profiles = [p for p in profiles if p.hospital == h1]
        total_gross = sum((p.base_salary for p in h1_profiles), Decimal("0.00"))
        total_deductions = (total_gross * Decimal("0.12")).quantize(Decimal("0.01"))
        total_net = total_gross - total_deductions

        payroll, _ = PayrollRun.objects.update_or_create(
            hospital=h1,
            payroll_month=prev_month_date.month,
            payroll_year=prev_month_date.year,
            defaults={
                "status": "PAID",
                "total_gross": total_gross,
                "total_deductions": total_deductions,
                "total_net": total_net,
                "processed_by": users["hr@medicore.local"],
                "processed_at": now - timedelta(days=5),
            },
        )
        for p in h1_profiles:
            tax = (p.base_salary * Decimal("0.10")).quantize(Decimal("0.01"))
            ded = (p.base_salary * Decimal("0.02")).quantize(Decimal("0.01"))
            net = p.base_salary - tax - ded
            Payslip.objects.update_or_create(
                payroll_run=payroll,
                staff=p,
                defaults={
                    "hospital": h1,
                    "basic_salary": p.base_salary,
                    "allowances": Decimal("0.00"),
                    "overtime_pay": Decimal("0.00"),
                    "deductions": ded,
                    "tax": tax,
                    "net_salary": net,
                    "paid_status": "PAID",
                },
            )

    def _seed_surgery(
        self,
        h1: Hospital,
        h2: Hospital,
        doctors: list[Doctor],
        patients: list[Patient],
        now,
    ) -> None:
        ot_specs = [
            (h1, "OT-1", "Cardiac Modular OT-1", OperationTheatre.TheatreType.CARDIAC, "Floor 3", OperationTheatre.Status.IN_USE),
            (h1, "OT-2", "Orthopedic Trauma OT-2", OperationTheatre.TheatreType.ORTHO, "Floor 2", OperationTheatre.Status.AVAILABLE),
            (h1, "OT-3", "General Surgery OT-3", OperationTheatre.TheatreType.GENERAL, "Floor 3", OperationTheatre.Status.STERILIZING),
            (h2, "NOT-1", "Northside Surgical Suite 1", OperationTheatre.TheatreType.GENERAL, "Floor 4", OperationTheatre.Status.AVAILABLE),
        ]
        ots = []
        for hospital, code, name, ttype, floor, st in ot_specs:
            ot, _ = OperationTheatre.objects.update_or_create(
                hospital=hospital,
                code=code,
                defaults={
                    "name": name,
                    "theatre_type": ttype,
                    "floor": floor,
                    "status": st,
                    "equipment_summary": "Laminar airflow, C-arm, multiparameter anesthesia workstation",
                },
            )
            ots.append(ot)

        base_day = now.replace(hour=10, minute=0, second=0, microsecond=0)
        surg_specs = [
            (h1, ots[0], doctors[0], patients[0], "Coronary Angiography & Stenting", base_day, base_day + timedelta(hours=2), "IN_PROGRESS", Decimal("85000.00")),
            (h1, ots[1], doctors[2], patients[2], "Right Femur ORIF", base_day + timedelta(days=1), base_day + timedelta(days=1, hours=3), "SCHEDULED", Decimal("72000.00")),
            (h1, ots[2], doctors[1], patients[4], "Laparoscopic Cholecystectomy", base_day - timedelta(days=1), base_day - timedelta(days=1) + timedelta(hours=2), "COMPLETED", Decimal("48000.00")),
            (h2, ots[3], doctors[3], patients[17], "Sentinel Lymph Node Biopsy", base_day + timedelta(days=2), base_day + timedelta(days=2, hours=2), "PRE_OP", Decimal("55000.00")),
        ]
        for hospital, ot, surgeon, patient, proc, start_dt, end_dt, st, cost in surg_specs:
            SurgerySchedule.objects.update_or_create(
                hospital=hospital,
                operation_theatre=ot,
                scheduled_start=start_dt,
                defaults={
                    "patient": patient,
                    "lead_surgeon": surgeon,
                    "anesthesiologist_name": "Dr. R. Subramanyam",
                    "procedure_name": proc,
                    "scheduled_end": end_dt,
                    "status": st,
                    "pre_op_checklist_done": True,
                    "pre_op_checklist_json": {"consent_signed": True, "npo_verified": True, "site_marked": True},
                    "estimated_cost": cost,
                },
            )

    def _seed_notifications_and_security(
        self,
        h1: Hospital,
        h2: Hospital,
        users: dict[str, User],
        invoices: list[Invoice],
        now,
    ) -> None:
        templates = [
            (h1, "APPT_REMINDER", "IN_APP", "Upcoming Appointment Reminder", "Hello {{patient_name}}, your appointment with {{doctor_name}} is scheduled for {{time}}."),
            (h1, "LAB_CRITICAL_ALERT", "IN_APP", "Critical Lab Result Alert", "Abnormal result flagged for {{patient_name}} ({{test_code}})."),
            (h1, "INVOICE_ISSUED", "EMAIL", "MediCore Invoice {{invoice_number}}", "Your invoice of {{amount}} is ready in the Patient Portal."),
        ]
        for hospital, code, channel, subj, body in templates:
            NotificationTemplate.objects.update_or_create(
                hospital=hospital,
                code=code,
                channel=channel,
                defaults={"subject_template": subj, "body_template": body},
            )

        notifs = [
            (h1, users["superadmin@medicore.local"], "Network Daily Operational Summary Ready", "Metro General and Northside Specialty Center KPIs have been refreshed.", "SYSTEM", "LOW", "/analytics"),
            (h1, users["admin@medicore.local"], "ICU Bed Occupancy Above 75%", "Cardiac ICU bed utilization reached 75%. Review discharge pipeline.", "SYSTEM", "HIGH", "/wards"),
            (h1, users["doctor@medicore.local"], "Critical Troponin I Result", "Patient Suresh Iyer (MRN-MC-0003) Troponin I returned 42.5 ng/L.", "LAB", "CRITICAL", "/laboratory"),
            (h1, users["nurse@medicore.local"], "Morning Shift Handover Ready", "General Medical Ward morning handover checklist requires review.", "EMERGENCY", "MEDIUM", "/nursing"),
            (h1, users["pharmacist@medicore.local"], "Low Stock & Expiry Alert", "Metformin 500mg and Salbutamol Inhaler are below reorder level; Atorvastatin batch expires in 20 days.", "PHARMACY", "HIGH", "/pharmacy"),
            (h1, users["lab@medicore.local"], "STAT Lab Order Queued", "Comprehensive Metabolic Panel STAT order received for MRN-MC-0005.", "LAB", "HIGH", "/laboratory"),
            (h1, users["accountant@medicore.local"], "Overdue Invoice Follow-up", f"Invoice {invoices[2].invoice_number} is past due date.", "BILLING", "MEDIUM", "/billing"),
            (h1, users["hr@medicore.local"], "Monthly Payroll Completed", "Previous month payroll batch marked PAID across 8 staff profiles.", "HR", "LOW", "/hr"),
            (h1, users["reception@medicore.local"], "OPD Queue Active", "Multiple patients checked in for morning cardiology clinic.", "APPOINTMENT", "LOW", "/appointments"),
            (h1, users["patient@medicore.local"], "Lab Report Available", "Your HbA1c diagnostic report is now verified and available.", "LAB", "MEDIUM", "/patient-portal"),
        ]
        for hospital, recipient, title, msg, cat, prio, url in notifs:
            Notification.objects.get_or_create(
                hospital=hospital,
                recipient=recipient,
                title=title,
                defaults={
                    "message": msg,
                    "category": cat,
                    "priority": prio,
                    "is_read": False,
                    "action_url": url,
                },
            )

        alerts = [
            (h1, "REPEATED_FAILED_LOGINS", "HIGH", "192.168.10.44", "4 failed login attempts detected within 3 minutes.", False),
            (h1, "AFTER_HOURS_EMR_EXPORT", "MEDIUM", "10.0.4.18", "Large clinical CSV export initiated outside core hours.", True),
            (h2, "NEW_DEVICE_ADMIN_LOGIN", "LOW", "172.16.2.90", "Hospital admin signed in from a recognized corporate subnet.", True),
        ]
        for hospital, atype, sev, ip, desc, resolved in alerts:
            SecurityAlert.objects.get_or_create(
                hospital=hospital,
                alert_type=atype,
                description=desc,
                defaults={
                    "severity": sev,
                    "source_ip": ip,
                    "user": users["admin@medicore.local"] if hospital == h1 else users["admin.north@medicore.local"],
                    "is_resolved": resolved,
                    "resolved_by": users["superadmin@medicore.local"] if resolved else None,
                    "resolved_at": now - timedelta(hours=5) if resolved else None,
                },
            )

        ReportSnapshot.objects.get_or_create(
            hospital=h1,
            report_type="EXECUTIVE",
            title="Initial Executive Baseline Snapshot",
            defaults={
                "parameters_json": {"period": "last_30_days"},
                "summary_json": {"hospitals": 2, "seeded_patients": 25},
                "generated_by": users["superadmin@medicore.local"],
            },
        )

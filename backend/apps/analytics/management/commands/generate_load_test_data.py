"""Management command to generate scalable synthetic load & benchmark datasets."""
from __future__ import annotations

import random
from datetime import date, time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.appointments.models import Appointment
from apps.billing.models import Invoice, InvoiceLineItem, Payment
from apps.doctors.models import Doctor
from apps.hospitals.models import Department, Hospital
from apps.laboratory.models import LabOrder, LabTestCatalog
from apps.patients.models import Patient
from apps.pharmacy.models import Medicine, MedicineBatch


class Command(BaseCommand):
    """Generates configurable synthetic clinical & financial records for load and AI calibration."""

    help = "Generate scalable synthetic load-test data across hospitals, patients, appointments, lab orders, and invoices."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--patients", type=int, default=40, help="Number of synthetic patients to create.")
        parser.add_argument("--appointments", type=int, default=60, help="Number of synthetic appointments.")
        parser.add_argument("--invoices", type=int, default=40, help="Number of synthetic invoices.")
        parser.add_argument("--lab-orders", type=int, default=30, help="Number of synthetic lab orders.")
        parser.add_argument("--seed", type=int, default=2026, help="Random seed for reproducible generation.")

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        rng = random.Random(options["seed"])
        hospital = Hospital.objects.filter(is_active=True).first()
        if hospital is None:
            hospital = Hospital.objects.create(
                code="MC-LOAD",
                name="MediCore Load Benchmark Hospital",
                city="Bengaluru",
                state="KA",
                country="India",
                bed_capacity=250,
            )

        dept = Department.objects.filter(hospital=hospital, is_active=True).first()
        if dept is None:
            dept = Department.objects.create(hospital=hospital, code="GENMED", name="General Medicine")

        doc = Doctor.objects.filter(hospital=hospital, is_active=True).first()
        if doc is None:
            doc_user, _ = User.objects.get_or_create(
                email="load.doctor@medicore.local",
                defaults={"first_name": "Load", "last_name": "Physician", "role": "doctor", "hospital": hospital},
            )
            doc_user.set_password("LoadBenchPass!2026")
            doc_user.save()
            doc = Doctor.objects.create(
                user=doc_user,
                hospital=hospital,
                department=dept,
                specialization="Internal Medicine",
                license_number=f"LOAD-DOC-{rng.randint(1000, 9999)}",
                consultation_fee=Decimal("650.00"),
            )

        existing_count = Patient.objects.filter(mrn__startswith="MC-LD-").count()
        created_patients = []
        blood_groups = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]
        for idx in range(options["patients"]):
            seq = existing_count + idx + 1
            p = Patient.objects.create(
                hospital=hospital,
                mrn=f"MC-LD-{seq:06d}",
                first_name=f"Synth{seq}",
                last_name=f"Patient{rng.randint(10, 99)}",
                date_of_birth=date(1955 + rng.randint(0, 55), rng.randint(1, 12), rng.randint(1, 28)),
                gender=rng.choice(["MALE", "FEMALE", "OTHER"]),
                blood_group=rng.choice(blood_groups),
                phone=f"98{rng.randint(10000000, 99999999)}",
                email=f"synth.pat.{seq}@medicore.local",
                city="Bengaluru",
            )
            created_patients.append(p)

        pool_patients = created_patients or list(Patient.objects.filter(hospital=hospital)[:20])
        base_day = timezone.localdate()
        statuses = ["SCHEDULED", "CHECKED_IN", "COMPLETED", "CANCELLED", "NO_SHOW"]
        created_appts = 0
        for idx in range(options["appointments"]):
            if not pool_patients:
                break
            pat = rng.choice(pool_patients)
            appt_day = base_day + timedelta(days=rng.randint(-15, 15))
            slot_hour = 8 + (idx % 9)
            slot_min = (idx // 9 * 15) % 60
            Appointment.objects.create(
                hospital=hospital,
                patient=pat,
                doctor=doc,
                department=dept,
                scheduled_date=appt_day,
                scheduled_time=time(slot_hour, slot_min),
                duration_minutes=15,
                visit_type="CONSULTATION",
                status=rng.choice(statuses),
                reason=rng.choice(["Fever & Cough", "Routine Follow-up", "Hypertension Check", "Joint Pain"]),
            )
            created_appts += 1

        created_inv = 0
        for idx in range(options["invoices"]):
            if not pool_patients:
                break
            pat = rng.choice(pool_patients)
            inv = Invoice.objects.create(
                hospital=hospital,
                patient=pat,
                invoice_number=f"INV-LD-{existing_count + idx + 1:06d}",
                due_date=base_day + timedelta(days=14),
                status="ISSUED",
            )
            qty = Decimal(str(rng.randint(1, 3)))
            price = Decimal(rng.choice(["450.00", "900.00", "1500.00"]))
            InvoiceLineItem.objects.create(
                invoice=inv,
                service_type="CONSULTATION",
                description="Load Test Clinical Service",
                quantity=qty,
                unit_price=price,
            )
            inv.recalculate_totals()
            if idx % 2 == 0:
                Payment.objects.create(
                    hospital=hospital,
                    invoice=inv,
                    amount=inv.total_amount,
                    payment_method=rng.choice(["UPI", "CARD", "CASH"]),
                    transaction_ref=f"PAY-LD-{existing_count + idx + 1:06d}",
                    paid_at=timezone.now(),
                )
            created_inv += 1

        test_item = LabTestCatalog.objects.filter(hospital=hospital).first()
        if test_item is None:
            test_item = LabTestCatalog.objects.create(
                hospital=hospital,
                code="CBC-LD",
                name="Complete Blood Count",
                category="HEMATOLOGY",
                price=Decimal("350.00"),
                turnaround_hours=4,
            )

        created_labs = 0
        for idx in range(options["lab_orders"]):
            if not pool_patients:
                break
            pat = rng.choice(pool_patients)
            LabOrder.objects.create(
                hospital=hospital,
                order_number=f"LAB-LD-{existing_count + idx + 1:06d}",
                patient=pat,
                ordered_by=doc.user,
                test=test_item,
                priority=rng.choice(["ROUTINE", "URGENT", "STAT"]),
                status=rng.choice(["PENDING", "SAMPLE_COLLECTED", "IN_PROGRESS", "VERIFIED"]),
            )
            created_labs += 1

        if Medicine.objects.filter(hospital=hospital, sku="PARA500-LD").first() is None:
            med = Medicine.objects.create(
                hospital=hospital,
                sku="PARA500-LD",
                name="Paracetamol 500mg Load",
                generic_name="Acetaminophen",
                category="ANALGESIC",
                dosage_form="TABLET",
                unit_price=Decimal("2.50"),
                reorder_level=100,
                current_stock=850,
            )
            MedicineBatch.objects.create(
                hospital=hospital,
                medicine=med,
                batch_number="BATCH-LD-01",
                expiry_date=base_day + timedelta(days=365),
                quantity_received=1000,
                quantity_remaining=850,
                cost_price=Decimal("1.20"),
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Load benchmark dataset ready: patients={len(created_patients)}, "
                f"appointments={created_appts}, invoices={created_inv}, lab_orders={created_labs}"
            )
        )

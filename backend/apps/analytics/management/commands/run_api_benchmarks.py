"""Management command to benchmark ORM query latency and database scale health."""
from __future__ import annotations

import json
import time

from django.core.management.base import BaseCommand
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.appointments.models import Appointment
from apps.billing.models import Invoice
from apps.hospitals.models import Hospital
from apps.ipd.models import IPDAdmission
from apps.patients.models import Patient
from apps.pharmacy.models import Medicine
from apps.wards.models import Bed


def run_benchmark_suite() -> dict[str, object]:
    """Execute representative ORM workloads and capture wall latency and SQL query counts."""
    workloads = {}

    def _measure(label: str, fn) -> None:
        t0 = time.perf_counter()
        with CaptureQueriesContext(connection) as ctx:
            count = fn()
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        workloads[label] = {"rows": count, "queries": len(ctx), "elapsed_ms": ms}

    _measure(
        "patients_list_prefetch",
        lambda: len(list(Patient.objects.select_related("hospital", "user").filter(is_active=True)[:50])),
    )
    _measure(
        "appointments_with_doctors",
        lambda: len(
            list(
                Appointment.objects.select_related("patient", "doctor", "department")
                .filter(is_active=True)[:50]
            )
        ),
    )
    _measure(
        "ipd_active_admissions",
        lambda: len(
            list(
                IPDAdmission.objects.select_related("patient", "ward", "bed", "attending_doctor")
                .filter(is_active=True, status="ADMITTED")[:50]
            )
        ),
    )
    _measure(
        "invoices_with_line_items",
        lambda: len(
            list(Invoice.objects.select_related("patient").prefetch_related("line_items")[:50])
        ),
    )
    _measure(
        "pharmacy_catalog_and_beds",
        lambda: Medicine.objects.filter(is_active=True).count() + Bed.objects.filter(is_active=True).count(),
    )

    total_ms = round(sum(w["elapsed_ms"] for w in workloads.values()), 2)
    return {
        "hospitals_count": Hospital.objects.count(),
        "total_elapsed_ms": total_ms,
        "workloads": workloads,
    }


class Command(BaseCommand):
    """Run non-destructive SQL latency benchmarks across MediCore tables."""

    help = "Run non-destructive ORM query count and latency benchmarks."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--json", action="store_true", help="Output structured JSON.")

    def handle(self, *args, **options) -> None:
        report = run_benchmark_suite()
        if options["json"]:
            self.stdout.write(json.dumps(report, indent=2))
        else:
            self.stdout.write(
                f"Benchmark finished in {report['total_elapsed_ms']} ms across {len(report['workloads'])} workloads."
            )

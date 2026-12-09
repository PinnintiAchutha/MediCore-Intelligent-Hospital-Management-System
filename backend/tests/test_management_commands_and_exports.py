"""Comprehensive tests for analytics management commands, data integrity checks, and reports."""
from __future__ import annotations

import io
import json
from datetime import date, timedelta
from decimal import Decimal

import openpyxl
import pytest
from apps.accounts.models import UserRole
from apps.analytics.management.commands.verify_data_integrity import collect_integrity_report
from apps.billing.models import Invoice
from apps.patients.models import Patient
from apps.pharmacy.models import Medicine, MedicineBatch
from django.core.management import call_command

pytestmark = pytest.mark.django_db


def test_generate_load_test_data_command_populates_records(hospital, department, doctor):
    out = io.StringIO()
    call_command(
        "generate_load_test_data",
        patients=8,
        appointments=10,
        invoices=6,
        lab_orders=5,
        seed=99,
        stdout=out,
    )
    text = out.getvalue()
    assert "patients=8" in text
    assert Patient.objects.filter(mrn__startswith="MC-LD-").count() >= 8


def test_verify_data_integrity_healthy_and_anomaly_detection(hospital, patient, ward_and_bed):
    ward, bed = ward_and_bed
    healthy = collect_integrity_report()
    assert healthy["status"] == "HEALTHY"
    assert healthy["total_critical_anomalies"] == 0

    # Inject an orphan occupied bed without BedAllocation
    bed.status = "OCCUPIED"
    bed.save()

    # Inject a PAID invoice with non-zero unpaid balance
    Invoice.objects.create(
        hospital=hospital,
        patient=patient,
        invoice_number="INV-ANOM-01",
        status="PAID",
        total_amount=Decimal("500.00"),
        paid_amount=Decimal("100.00"),
    )

    # Inject expired pharmacy batch still having positive remaining stock
    med = Medicine.objects.create(hospital=hospital, sku="INT-EXP", name="Expired Test", unit_price=Decimal("5.00"))
    MedicineBatch.objects.create(
        hospital=hospital,
        medicine=med,
        batch_number="EXP-001",
        quantity_received=10,
        quantity_remaining=5,
        expiry_date=date.today() - timedelta(days=3),
        cost_price=Decimal("2.00"),
    )

    report = collect_integrity_report()
    assert report["status"] == "ISSUES_DETECTED"
    assert report["total_critical_anomalies"] >= 2
    assert report["checks"]["orphan_occupied_beds"] >= 1
    assert report["checks"]["paid_invoices_nonzero_balance"] >= 1
    assert report["expired_stock_batches_warning"] >= 1

    cli_out = io.StringIO()
    call_command("verify_data_integrity", json=True, stdout=cli_out)
    parsed = json.loads(cli_out.getvalue())
    assert parsed["status"] == "ISSUES_DETECTED"


@pytest.mark.parametrize(
    "role",
    [
        UserRole.SUPER_ADMIN,
        UserRole.HOSPITAL_ADMIN,
        UserRole.DOCTOR,
        UserRole.NURSE,
        UserRole.RECEPTIONIST,
        UserRole.PHARMACIST,
        UserRole.LAB_TECH,
        UserRole.ACCOUNTANT,
        UserRole.HR_MANAGER,
        UserRole.PATIENT,
    ],
)
def test_analytics_dashboard_returns_structured_payload_for_all_10_roles(auth_client_for, hospital, role):
    client = auth_client_for(role, hospital)
    res = client.get("/api/v1/analytics/dashboard/")
    assert res.status_code == 200
    assert "kpi_cards" in res.data
    assert "admissions_trend" in res.data
    assert "department_workload" in res.data
    assert "revenue_vs_collections" in res.data
    assert "bed_occupancy_by_ward" in res.data
    assert "appointment_status_breakdown" in res.data


def test_analytics_xlsx_and_csv_exports_parse_cleanly(auth_client_for, hospital, patient, doctor, department):
    call_command("generate_load_test_data", patients=3, appointments=3, invoices=3, lab_orders=2)
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)

    xlsx_res = admin.get("/api/v1/analytics/export-xlsx/")
    assert xlsx_res.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(xlsx_res.content))
    assert len(wb.sheetnames) == 4
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        assert ws.max_row >= 1

    csv_res = admin.get("/api/v1/analytics/export-csv/?report_type=clinical")
    assert csv_res.status_code == 200
    assert len(csv_res.content) > 10

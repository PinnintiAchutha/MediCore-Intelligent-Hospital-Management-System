"""Multi-sheet Excel (.xlsx) workbook export service for MediCore Executive Reporting."""
from __future__ import annotations

import io
from decimal import Decimal

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from apps.billing.models import Invoice
from apps.ipd.models import IPDAdmission
from apps.pharmacy.models import Medicine
from apps.wards.models import Bed


def _style_header(ws) -> None:
    header_fill = PatternFill(start_color="1557C0", end_color="1557C0", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font


def build_executive_xlsx_bytes(hospital_id: str | None = None) -> bytes:
    """Generate a 4-sheet executive Excel workbook from live MediCore database tables."""
    wb = Workbook()

    # Sheet 1: Clinical IPD Admissions
    ws_ipd = wb.active
    ws_ipd.title = "IPD Admissions"
    ws_ipd.append(["Admission #", "Hospital", "Patient MRN", "Patient Name", "Department", "Type", "Status", "Admitted At"])
    _style_header(ws_ipd)
    ipd_qs = IPDAdmission.objects.select_related("hospital", "patient", "department").filter(is_active=True)
    if hospital_id:
        ipd_qs = ipd_qs.filter(hospital_id=hospital_id)
    for adm in ipd_qs.order_by("-admitted_at")[:500]:
        ws_ipd.append([
            adm.admission_number,
            adm.hospital.code,
            adm.patient.mrn,
            adm.patient.full_name,
            adm.department.name if adm.department_id else "",
            adm.admission_type,
            adm.status,
            adm.admitted_at.strftime("%Y-%m-%d %H:%M"),
        ])

    # Sheet 2: Billing & Receivables
    ws_fin = wb.create_sheet("Billing Invoices")
    ws_fin.append(["Invoice #", "Patient MRN", "Patient Name", "Encounter", "Total ($)", "Paid ($)", "Balance ($)", "Status"])
    _style_header(ws_fin)
    inv_qs = Invoice.objects.select_related("patient").filter(is_active=True)
    if hospital_id:
        inv_qs = inv_qs.filter(hospital_id=hospital_id)
    for inv in inv_qs.order_by("-created_at")[:500]:
        ws_fin.append([
            inv.invoice_number,
            inv.patient.mrn,
            inv.patient.full_name,
            inv.encounter_type,
            float(inv.total_amount or Decimal("0")),
            float(inv.paid_amount or Decimal("0")),
            float(inv.balance_due),
            inv.status,
        ])

    # Sheet 3: Pharmacy Inventory
    ws_ph = wb.create_sheet("Pharmacy Stock")
    ws_ph.append(["SKU", "Medicine Name", "Generic", "Category", "Stock", "Reorder Level", "Unit Price ($)"])
    _style_header(ws_ph)
    med_qs = Medicine.objects.filter(is_active=True)
    if hospital_id:
        med_qs = med_qs.filter(hospital_id=hospital_id)
    for med in med_qs.order_by("name")[:500]:
        ws_ph.append([
            med.sku,
            med.name,
            med.generic_name,
            med.category,
            med.current_stock,
            med.reorder_level,
            float(med.unit_price),
        ])

    # Sheet 4: Bed Capacity
    ws_bed = wb.create_sheet("Ward Beds")
    ws_bed.append(["Ward", "Bed #", "Type", "Status", "Daily Rate ($)"])
    _style_header(ws_bed)
    bed_qs = Bed.objects.select_related("ward").filter(is_active=True)
    if hospital_id:
        bed_qs = bed_qs.filter(hospital_id=hospital_id)
    for bed in bed_qs.order_by("ward__name", "bed_number")[:500]:
        ws_bed.append([
            bed.ward.name,
            bed.bed_number,
            bed.bed_type,
            bed.status,
            float(bed.daily_rate),
        ])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()

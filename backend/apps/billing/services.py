"""PDF Receipt & Financial Statement generation service for MediCore Billing."""
from __future__ import annotations

import io

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from apps.billing.models import Invoice


def generate_invoice_pdf_bytes(invoice: Invoice) -> bytes:
    """Render an itemized hospital invoice & payment receipt PDF via ReportLab."""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    y = height - 50
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, f"{invoice.hospital.name} — Official Billing Invoice")
    y -= 20
    pdf.setFont("Helvetica", 10)
    pdf.drawString(50, y, f"Hospital Code: {invoice.hospital.code} | Address: {invoice.hospital.address}")
    y -= 14
    pdf.line(50, y, width - 50, y)
    y -= 24

    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(50, y, f"Invoice #: {invoice.invoice_number}")
    pdf.drawString(320, y, f"Status: {invoice.status}")
    y -= 16
    pdf.setFont("Helvetica", 10)
    pdf.drawString(50, y, f"Patient: {invoice.patient.full_name} (MRN: {invoice.patient.mrn})")
    pdf.drawString(320, y, f"Encounter: {invoice.encounter_type}")
    y -= 16
    pdf.drawString(50, y, f"Due Date: {invoice.due_date or 'Upon Receipt'}")
    y -= 24

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(50, y, "Service")
    pdf.drawString(160, y, "Description")
    pdf.drawString(390, y, "Qty")
    pdf.drawString(440, y, "Unit ($)")
    pdf.drawString(510, y, "Total ($)")
    y -= 8
    pdf.line(50, y, width - 50, y)
    y -= 16

    pdf.setFont("Helvetica", 9)
    for item in invoice.line_items.filter(is_active=True):
        if y < 100:
            pdf.showPage()
            y = height - 60
        pdf.drawString(50, y, item.service_type[:16])
        pdf.drawString(160, y, item.description[:38])
        pdf.drawString(390, y, str(item.quantity))
        pdf.drawString(440, y, f"{item.unit_price:.2f}")
        pdf.drawString(510, y, f"{item.line_total:.2f}")
        y -= 15

    y -= 10
    pdf.line(350, y, width - 50, y)
    y -= 18
    pdf.setFont("Helvetica", 10)
    pdf.drawString(360, y, f"Subtotal: ${invoice.subtotal:.2f}")
    y -= 15
    pdf.drawString(360, y, f"Discount: -${invoice.discount_amount:.2f}")
    y -= 15
    pdf.drawString(360, y, f"Tax: ${invoice.tax_amount:.2f}")
    y -= 16
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(360, y, f"Total: ${invoice.total_amount:.2f}")
    y -= 16
    pdf.drawString(360, y, f"Paid: ${invoice.paid_amount:.2f}")
    y -= 16
    pdf.drawString(360, y, f"Balance Due: ${invoice.balance_due:.2f}")

    pdf.setFont("Helvetica-Oblique", 8)
    pdf.drawString(50, 45, "Generated electronically by MediCore Enterprise Billing System.")
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()

"""ReportLab PDF Discharge Summary generator for MediCore IPD."""
from __future__ import annotations

import io
import textwrap

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from apps.ipd.models import DischargeSummary


def _draw_wrapped(pdf: canvas.Canvas, x: int, y: int, label: str, text: str, width_chars: int = 85) -> int:
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(x, y, label)
    y -= 14
    pdf.setFont("Helvetica", 9)
    for line in textwrap.wrap(text or "N/A", width=width_chars):
        pdf.drawString(x + 10, y, line)
        y -= 13
    return y - 8


def generate_discharge_pdf_bytes(summary: DischargeSummary) -> bytes:
    """Render an official IPD Discharge Summary PDF document."""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    y = height - 50

    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawString(50, y, f"{summary.hospital.name} — IPD Discharge Summary")
    y -= 18
    pdf.setFont("Helvetica", 9)
    pdf.drawString(
        50,
        y,
        f"Admission #: {summary.admission.admission_number} | Disposition: {summary.discharge_disposition} | Finalized: {summary.is_finalized}",
    )
    y -= 12
    pdf.line(50, y, width - 50, y)
    y -= 20

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(50, y, f"Patient: {summary.patient.full_name} (MRN: {summary.patient.mrn})")
    y -= 15
    pdf.setFont("Helvetica", 9)
    pdf.drawString(50, y, f"Admitted: {summary.admission.admitted_at.strftime('%Y-%m-%d %H:%M')}")
    if summary.discharge_datetime:
        pdf.drawString(280, y, f"Discharged: {summary.discharge_datetime.strftime('%Y-%m-%d %H:%M')}")
    y -= 24

    y = _draw_wrapped(pdf, 50, y, "Final Diagnosis:", summary.final_diagnosis)
    y = _draw_wrapped(pdf, 50, y, "Hospital Course:", summary.hospital_course)
    y = _draw_wrapped(pdf, 50, y, "Discharge Medications:", summary.discharge_medications_summary)
    y = _draw_wrapped(pdf, 50, y, "Follow-Up Instructions:", summary.follow_up_instructions)

    pdf.setFont("Helvetica-Oblique", 8)
    preparer = summary.prepared_by.get_full_name() if summary.prepared_by_id else "Attending Clinician"
    pdf.drawString(50, 50, f"Prepared by: {preparer} | MediCore Clinical Documentation System")
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()

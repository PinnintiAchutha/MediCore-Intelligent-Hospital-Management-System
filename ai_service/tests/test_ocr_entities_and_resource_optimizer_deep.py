"""Deep tests for OCR medical entity extraction regexes and resource optimizer edge cases."""
from __future__ import annotations

from app.schemas.ai_schemas import DepartmentInput, ResourceOptimizeRequest
from app.services.ocr_intelligence import extract_medical_entities
from app.services.resource_optimizer import optimize_hospital_resources


def test_extract_medical_entities_parses_clinical_vitals_labs_meds_and_amounts():
    sample = """
    HOSPITAL DISCHARGE SUMMARY
    Patient Name: Kavita Deshmukh
    MRN: MC-2026-4412
    Date: 2026-12-08
    BP: 142/88 mmHg | HR: 96 bpm | SpO2: 95% | Temp: 38.2°C
    Hemoglobin: 11.2 g/dL
    HbA1c: 7.8 %
    Serum Creatinine: 1.45 mg/dL
    Medications: Amoxicillin 500mg, Metformin 500mg, Atorvastatin 20mg
    Total Billed: $1,450.00
    """
    entities = extract_medical_entities(sample)
    assert any("Kavita" in n for n in entities.patient_names)
    assert any("MC-2026-4412" in m for m in entities.mrns)
    assert "2026-12-08" in entities.dates
    assert len(entities.vitals) >= 2
    assert len(entities.lab_values) >= 2
    assert len(entities.medications) >= 1


def test_resource_optimizer_handles_zero_capacity_department_safely():
    out = optimize_hospital_resources(
        ResourceOptimizeRequest(
            departments=[
                DepartmentInput(
                    department_name="Outpatient Telehealth",
                    current_patients=12,
                    incoming_queue=2,
                    allocated_beds=0,
                    occupied_beds=0,
                    doctors_on_duty=3,
                    nurses_on_duty=2,
                    avg_wait_minutes=10.0,
                    acuity_level="LOW",
                ),
                DepartmentInput(
                    department_name="Medical ICU",
                    current_patients=20,
                    incoming_queue=5,
                    allocated_beds=20,
                    occupied_beds=20,
                    doctors_on_duty=2,
                    nurses_on_duty=3,
                    avg_wait_minutes=20.0,
                    acuity_level="CRITICAL",
                ),
            ]
        )
    )
    assert len(out.department_analyses) == 2
    icu = next(d for d in out.department_analyses if d.department_name == "Medical ICU")
    assert icu.bed_utilization_pct == 100.0
    assert icu.bottleneck_score >= 50.0

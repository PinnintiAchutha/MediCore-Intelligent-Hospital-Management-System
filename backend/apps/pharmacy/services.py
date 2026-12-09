"""Clinical medication safety & allergy-cross-check decision support for Pharmacy."""
from __future__ import annotations

from typing import Any

from apps.emr.models import Allergy
from apps.pharmacy.models import Prescription


def check_prescription_safety(prescription: Prescription) -> dict[str, Any]:
    """Cross-check prescribed medicines against patient allergies, duplicate generics, and warnings.

    Note: Decision-support verification only; does not override clinician judgment.
    """
    patient = prescription.patient
    allergies = list(
        Allergy.objects.filter(
            hospital=prescription.hospital,
            patient=patient,
            is_active=True,
            status="ACTIVE",
        )
    )
    items = list(prescription.items.select_related("medicine").filter(is_active=True))

    allergy_conflicts: list[dict[str, str]] = []
    interaction_notes: list[dict[str, str]] = []
    seen_generics: dict[str, str] = {}
    duplicate_therapies: list[dict[str, str]] = []

    for item in items:
        med = item.medicine
        med_text = f"{med.name} {med.generic_name}".lower()
        for allergy in allergies:
            allergen_lower = allergy.allergen.strip().lower()
            if allergen_lower and (allergen_lower in med_text or med.generic_name.lower() in allergen_lower):
                allergy_conflicts.append(
                    {
                        "medicine": med.name,
                        "allergen": allergy.allergen,
                        "severity": allergy.severity,
                        "reaction": allergy.reaction,
                    }
                )
        if med.interaction_warnings:
            interaction_notes.append(
                {
                    "medicine": med.name,
                    "warning": med.interaction_warnings,
                }
            )
        gen_key = (med.generic_name or med.name).strip().lower()
        if gen_key in seen_generics:
            duplicate_therapies.append(
                {
                    "generic_name": med.generic_name,
                    "first_medicine": seen_generics[gen_key],
                    "duplicate_medicine": med.name,
                }
            )
        else:
            seen_generics[gen_key] = med.name

    has_critical = any(c["severity"] in {"SEVERE", "LIFE_THREATENING"} for c in allergy_conflicts)
    return {
        "prescription_number": prescription.prescription_number,
        "patient_mrn": patient.mrn,
        "safe_to_dispense_without_override": len(allergy_conflicts) == 0 and len(duplicate_therapies) == 0,
        "risk_level": "CRITICAL" if has_critical else ("WARNING" if (allergy_conflicts or duplicate_therapies) else "CLEAR"),
        "allergy_conflicts": allergy_conflicts,
        "duplicate_therapies": duplicate_therapies,
        "interaction_notes": interaction_notes,
        "decision_support_notice": "Pharmacist and prescribing clinician review required before dispensing.",
    }

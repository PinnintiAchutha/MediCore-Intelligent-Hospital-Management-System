"""Clinical decision-support rules for allergy screening and vital sign escalation."""
from __future__ import annotations

from typing import Any

from apps.emr.models import Allergy, VitalSign

DRUG_CLASS_CROSS_REACTIVITY: dict[str, tuple[str, ...]] = {
    "penicillin": ("amoxicillin", "ampicillin", "piperacillin", "tazobactam", "augmentin", "nafcillin"),
    "cephalosporin": ("ceftriaxone", "cefazolin", "cefuroxime", "cefepime", "cephalexin"),
    "sulfa": ("sulfamethoxazole", "trimethoprim", "bactrim", "furosemide", "celecoxib"),
    "nsaid": ("ibuprofen", "naproxen", "diclofenac", "ketorolac", "aspirin", "indomethacin"),
    "opioid": ("morphine", "oxycodone", "fentanyl", "codeine", "tramadol"),
}

HIGH_RISK_DRUG_PAIRS: list[tuple[str, str, str]] = [
    ("warfarin", "aspirin", "Elevated bleeding risk when combining anticoagulant with NSAID/antiplatelet."),
    ("warfarin", "ibuprofen", "GI hemorrhage risk with concurrent warfarin and NSAID therapy."),
    ("lisinopril", "spironolactone", "Monitor serum potassium closely for hyperkalemia risk."),
    ("metformin", "contrast", "Hold metformin per protocol around iodinated contrast administration."),
    ("azithromycin", "amiodarone", "Additive QT-prolongation risk; verify baseline ECG QTc."),
]


def evaluate_medication_safety_for_patient(
    patient_id: str,
    proposed_medications: list[str],
) -> dict[str, Any]:
    """Screen proposed medications against documented active patient allergies and known drug pairs.

    Advisory aid only; final prescribing authority rests with the licensed clinician.
    """
    active_allergies = list(
        Allergy.objects.filter(patient_id=patient_id, is_active=True).values("allergen", "severity", "reaction")
    )
    meds_clean = [m.strip() for m in proposed_medications if m and m.strip()]
    meds_lower = [m.lower() for m in meds_clean]

    allergy_alerts: list[dict[str, str]] = []
    for med_raw, med in zip(meds_clean, meds_lower):
        for alg in active_allergies:
            allergen_name = str(alg["allergen"]).strip()
            alg_low = allergen_name.lower()
            if not alg_low:
                continue
            if alg_low in med or med in alg_low:
                allergy_alerts.append(
                    {
                        "medication": med_raw,
                        "allergen": allergen_name,
                        "severity": str(alg.get("severity") or "MODERATE"),
                        "match_type": "DIRECT",
                        "message": f"Direct allergen match between '{med_raw}' and recorded allergy '{allergen_name}'.",
                    }
                )
                continue
            for drug_class, members in DRUG_CLASS_CROSS_REACTIVITY.items():
                if drug_class in alg_low and any(tok in med for tok in members):
                    allergy_alerts.append(
                        {
                            "medication": med_raw,
                            "allergen": allergen_name,
                            "severity": str(alg.get("severity") or "MODERATE"),
                            "match_type": "CLASS_CROSS_REACTIVITY",
                            "message": (
                                f"Potential {drug_class} cross-reactivity: '{med_raw}' "
                                f"against documented allergy '{allergen_name}'."
                            ),
                        }
                    )

    interaction_alerts: list[dict[str, str]] = []
    for d1, d2, warning in HIGH_RISK_DRUG_PAIRS:
        has_d1 = any(d1 in m for m in meds_lower)
        has_d2 = any(d2 in m for m in meds_lower)
        if has_d1 and has_d2:
            interaction_alerts.append({"pair": f"{d1} + {d2}", "severity": "HIGH", "message": warning})

    latest_vital = (
        VitalSign.objects.filter(patient_id=patient_id, is_active=True)
        .order_by("-recorded_at", "-created_at")
        .first()
    )
    vital_flags: list[str] = []
    if latest_vital is not None:
        if latest_vital.spo2_pct is not None and latest_vital.spo2_pct < 92:
            vital_flags.append(f"Hypoxemia alert: SpO2 {latest_vital.spo2_pct}%")
        if latest_vital.systolic_bp is not None and latest_vital.systolic_bp < 90:
            vital_flags.append(f"Hypotension alert: SBP {latest_vital.systolic_bp} mmHg")
        if latest_vital.heart_rate_bpm is not None and latest_vital.heart_rate_bpm > 125:
            vital_flags.append(f"Tachycardia alert: HR {latest_vital.heart_rate_bpm} bpm")

    return {
        "patient_id": str(patient_id),
        "medications_checked": meds_clean,
        "allergy_alerts": allergy_alerts,
        "interaction_alerts": interaction_alerts,
        "latest_vital_flags": vital_flags,
        "has_safety_warnings": bool(allergy_alerts or interaction_alerts or vital_flags),
        "clinical_disclaimer": "Decision-support screening only; licensed clinician verification is mandatory.",
    }

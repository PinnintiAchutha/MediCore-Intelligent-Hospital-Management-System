"""Reproducible seeded synthetic healthcare dataset generators for offline training."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

DOCUMENT_CATEGORIES = (
    "LAB_REPORT",
    "PRESCRIPTION",
    "DISCHARGE_SUMMARY",
    "RADIOLOGY_REPORT",
    "INSURANCE_CLAIM",
)

MEDICINE_CATEGORIES = (
    "ANTIBIOTIC",
    "ANALGESIC",
    "RESPIRATORY",
    "CARDIOVASCULAR",
    "ANTIDIABETIC",
    "IV_FLUID",
)


def generate_admission_dataset(n_days: int = 730, seed: int = 42) -> pd.DataFrame:
    """Generate synthetic daily hospital admissions and bed occupancy telemetry."""
    rng = np.random.default_rng(seed)
    start_dt = date(2024, 1, 1)
    total_beds = 200

    dates = [start_dt + timedelta(days=i) for i in range(n_days)]
    day_of_week = np.array([d.weekday() for d in dates], dtype=int)
    month = np.array([d.month for d in dates], dtype=int)
    day_of_year = np.array([d.timetuple().tm_yday for d in dates], dtype=float)

    # Season index peaks in winter months (Dec-Feb) and dips in summer
    season_index = np.round(0.5 + 0.4 * np.cos(2 * np.pi * (day_of_year - 15) / 365.0), 4)
    flu_index = np.clip(
        0.15 + 0.55 * np.maximum(0.0, np.cos(2 * np.pi * (day_of_year - 20) / 365.0))
        + rng.normal(0.0, 0.06, size=n_days),
        0.02,
        1.0,
    )
    flu_index = np.round(flu_index, 4)

    # Periodic public holidays (~3.5% of days)
    holiday_flag = (rng.random(n_days) < 0.035).astype(int)

    # Weekday effect: Mon/Tue higher elective + referral admissions, Sat/Sun lower
    dow_effect = np.array([6.0, 5.0, 3.0, 2.0, 1.0, -7.0, -9.0])[day_of_week]

    er_arrivals = (
        42.0
        + 16.0 * flu_index
        + 8.0 * season_index
        + np.where(day_of_week == 0, 5.0, 0.0)
        + np.where(day_of_week >= 5, 4.0, 0.0)
        + 6.0 * holiday_flag
        + rng.normal(0.0, 2.5, size=n_days)
    )
    er_arrivals = np.clip(np.round(er_arrivals), 15, 130).astype(int)

    avg_los = np.round(
        np.clip(
            3.8 + 0.9 * flu_index + 0.4 * season_index + rng.normal(0.0, 0.22, size=n_days),
            2.2,
            8.5,
        ),
        2,
    )

    daily_admissions = (
        18.0
        + 0.42 * er_arrivals
        + dow_effect
        + 10.0 * flu_index
        + 5.0 * season_index
        - 4.5 * holiday_flag
        + rng.normal(0.0, 1.8, size=n_days)
    )
    daily_admissions = np.clip(np.round(daily_admissions), 10, 95).astype(int)

    # Bed occupancy correlates with rolling admissions, avg_los, and flu surges
    occupied_beds = np.zeros(n_days, dtype=int)
    current_occ = 138.0
    for i in range(n_days):
        discharges = current_occ / max(avg_los[i], 1.5)
        current_occ = current_occ + daily_admissions[i] - discharges
        current_occ = float(np.clip(current_occ, 75.0, total_beds))
        occupied_beds[i] = int(round(current_occ))

    bed_occupancy_pct = np.round((occupied_beds / total_beds) * 100.0, 2)

    return pd.DataFrame(
        {
            "date": [d.isoformat() for d in dates],
            "daily_admissions": daily_admissions,
            "er_arrivals": er_arrivals,
            "occupied_beds": occupied_beds,
            "total_beds": total_beds,
            "day_of_week": day_of_week,
            "month": month,
            "season_index": season_index,
            "flu_index": flu_index,
            "holiday_flag": holiday_flag,
            "avg_los": avg_los,
            "bed_occupancy_pct": bed_occupancy_pct,
        }
    )


def generate_noshow_dataset(n_rows: int = 3000, seed: int = 42) -> pd.DataFrame:
    """Generate synthetic outpatient appointment no-show classification dataset."""
    rng = np.random.default_rng(seed)

    lead_time_days = rng.integers(0, 61, size=n_rows)
    age = np.clip(np.round(rng.normal(42, 16, size=n_rows)), 1, 92).astype(int)
    previous_noshows = rng.poisson(0.55, size=n_rows)
    previous_noshows = np.clip(previous_noshows, 0, 8)
    previous_visits = np.clip(rng.poisson(4.0, size=n_rows), 0, 30)
    distance_km = np.round(np.clip(rng.exponential(11.0, size=n_rows), 0.5, 95.0), 1)
    sms_reminder_sent = (rng.random(n_rows) < 0.72).astype(int)
    is_monday = (rng.random(n_rows) < 0.22).astype(int)
    morning_slot = (rng.random(n_rows) < 0.54).astype(int)
    rain_indicator = (rng.random(n_rows) < 0.18).astype(int)
    insurance_active = (rng.random(n_rows) < 0.80).astype(int)

    # Strong clinically intuitive log-odds signal
    logits = (
        -2.05
        + 0.048 * lead_time_days
        + 0.92 * previous_noshows
        - 0.14 * np.minimum(previous_visits, 10)
        + 0.032 * distance_km
        - 1.05 * sms_reminder_sent
        + 0.42 * is_monday
        - 0.24 * morning_slot
        + 0.65 * rain_indicator
        - 0.75 * insurance_active
        - 0.014 * np.maximum(age - 25, 0)
        + rng.normal(0.0, 0.35, size=n_rows)
    )
    probs = 1.0 / (1.0 + np.exp(-logits))
    no_show = (rng.random(n_rows) < probs).astype(int)

    return pd.DataFrame(
        {
            "lead_time_days": lead_time_days,
            "age": age,
            "previous_noshows": previous_noshows,
            "previous_visits": previous_visits,
            "distance_km": distance_km,
            "sms_reminder_sent": sms_reminder_sent,
            "is_monday": is_monday,
            "morning_slot": morning_slot,
            "rain_indicator": rain_indicator,
            "insurance_active": insurance_active,
            "no_show": no_show,
        }
    )


def generate_medicine_demand_dataset(n_rows: int = 1800, seed: int = 42) -> pd.DataFrame:
    """Generate synthetic daily pharmacy medicine unit consumption dataset."""
    rng = np.random.default_rng(seed)

    categories = rng.choice(MEDICINE_CATEGORIES, size=n_rows)
    category_base = {
        "ANTIBIOTIC": 36.0,
        "ANALGESIC": 58.0,
        "RESPIRATORY": 28.0,
        "CARDIOVASCULAR": 42.0,
        "ANTIDIABETIC": 34.0,
        "IV_FLUID": 50.0,
    }
    resp_sensitivity = {
        "ANTIBIOTIC": 24.0,
        "ANALGESIC": 8.0,
        "RESPIRATORY": 38.0,
        "CARDIOVASCULAR": 4.0,
        "ANTIDIABETIC": 3.0,
        "IV_FLUID": 16.0,
    }

    day_of_week = rng.integers(0, 7, size=n_rows)
    daily_opd_volume = np.clip(
        np.round(210 + np.where(day_of_week >= 5, -75, 20) + rng.normal(0, 35, size=n_rows)),
        60,
        450,
    ).astype(int)
    active_ipd_count = np.clip(np.round(rng.normal(145, 22, size=n_rows)), 60, 240).astype(int)
    seasonal_respiratory_index = np.round(np.clip(rng.beta(2.2, 3.0, size=n_rows), 0.05, 1.0), 3)

    base_vec = np.array([category_base[c] for c in categories])
    resp_vec = np.array([resp_sensitivity[c] for c in categories])
    dow_mult = np.array([1.10, 1.06, 1.04, 1.02, 1.00, 0.78, 0.72])[day_of_week]

    true_signal = (
        base_vec
        + 0.14 * daily_opd_volume
        + 0.22 * active_ipd_count
        + resp_vec * seasonal_respiratory_index
    ) * dow_mult

    prev_30d_avg_dispensed = np.round(
        np.clip(true_signal / dow_mult + rng.normal(0, 4.0, size=n_rows), 5.0, 300.0),
        2,
    )
    prev_7d_avg_dispensed = np.round(
        np.clip(
            0.7 * prev_30d_avg_dispensed + 0.3 * true_signal + rng.normal(0, 3.0, size=n_rows),
            5.0,
            320.0,
        ),
        2,
    )

    units_consumed = np.round(
        np.clip(
            0.55 * true_signal + 0.32 * prev_7d_avg_dispensed + 0.13 * prev_30d_avg_dispensed
            + rng.normal(0, 2.8, size=n_rows),
            4.0,
            350.0,
        ),
        1,
    )

    return pd.DataFrame(
        {
            "medicine_category": categories,
            "daily_opd_volume": daily_opd_volume,
            "active_ipd_count": active_ipd_count,
            "seasonal_respiratory_index": seasonal_respiratory_index,
            "prev_7d_avg_dispensed": prev_7d_avg_dispensed,
            "prev_30d_avg_dispensed": prev_30d_avg_dispensed,
            "day_of_week": day_of_week,
            "units_consumed": units_consumed,
        }
    )


def generate_medical_document_corpus(seed: int = 42) -> pd.DataFrame:
    """Generate 350 labeled synthetic medical document snippets across 5 clinical/admin types."""
    rng = np.random.default_rng(seed)

    first_names = ["Aarav", "Elena", "Marcus", "Priya", "Liam", "Sophia", "Noah", "Nadia", "Lucas", "Maya"]
    last_names = ["Sharma", "Rostova", "Vance", "Patel", "OConnor", "Chen", "Alvarez", "Nair", "Kim", "Brooks"]
    doctors = ["Dr. Evelyn Carter", "Dr. Rajesh Menon", "Dr. Sarah Jenkins", "Dr. David Wu", "Dr. Hannah Lee"]

    records: list[dict[str, str]] = []
    n_per_class = 70  # 70 * 5 = 350 documents

    for idx in range(n_per_class):
        patient = f"{rng.choice(first_names)} {rng.choice(last_names)}"
        mrn = f"MRN-{100000 + idx * 17 + int(rng.integers(1, 9))}"
        dt = (date(2025, 1, 1) + timedelta(days=int(rng.integers(0, 360)))).isoformat()
        doc_name = str(rng.choice(doctors))

        # 1. LAB_REPORT
        hb = round(float(rng.uniform(10.8, 16.5)), 1)
        wbc = round(float(rng.uniform(4.2, 13.8)), 1)
        glu = int(rng.integers(78, 215))
        hba1c = round(float(rng.uniform(5.1, 8.9)), 1)
        records.append(
            {
                "document_type": "LAB_REPORT",
                "text": (
                    f"CLINICAL PATHOLOGY LABORATORY REPORT | Date: {dt} | Patient Name: {patient} | "
                    f"MRN: {mrn} | Ordering Physician: {doc_name}. "
                    f"Complete Blood Count (CBC) and Metabolic Panel: Hemoglobin {hb} g/dL (Ref 12.0-17.0), "
                    f"WBC Count {wbc} x10^9/L, Platelets {int(rng.integers(150, 410))} x10^9/L, "
                    f"Fasting Glucose {glu} mg/dL, HbA1c {hba1c} %, Serum Creatinine {round(float(rng.uniform(0.7, 1.5)), 2)} mg/dL. "
                    f"Specimen: Whole Blood / Serum. Verified by Hematology Lab Technician."
                ),
            }
        )

        # 2. PRESCRIPTION
        meds = [
            ("Amoxicillin 500mg", "1 capsule every 8 hours for 7 days"),
            ("Metformin 500mg", "1 tablet twice daily with meals for 30 days"),
            ("Lisinopril 10mg", "1 tablet once daily in the morning for 30 days"),
            ("Azithromycin 250mg", "1 tablet daily for 5 days"),
            ("Atorvastatin 20mg", "1 tablet at bedtime for 30 days"),
            ("Paracetamol 650mg", "1 tablet every 6 hours as needed for fever"),
        ]
        m1, d1 = meds[idx % len(meds)]
        m2, d2 = meds[(idx + 2) % len(meds)]
        records.append(
            {
                "document_type": "PRESCRIPTION",
                "text": (
                    f"OUTPATIENT PHARMACY PRESCRIPTION (Rx) | Date: {dt} | Patient Name: {patient} | "
                    f"MRN: {mrn} | Prescriber: {doc_name}. "
                    f"Rx 1: {m1} - Sig: {d1}. Refills: {int(rng.integers(0, 3))}. "
                    f"Rx 2: {m2} - Sig: {d2}. Dispense as written. "
                    f"Pharmacy Dispensing Instructions: Counsel patient on adherence and drug interactions."
                ),
            }
        )

        # 3. DISCHARGE_SUMMARY
        bp_sys = int(rng.integers(108, 148))
        bp_dia = int(rng.integers(68, 92))
        los = int(rng.integers(2, 9))
        records.append(
            {
                "document_type": "DISCHARGE_SUMMARY",
                "text": (
                    f"INPATIENT DISCHARGE SUMMARY | Admission Date: {dt} | Length of Stay: {los} days | "
                    f"Patient Name: {patient} | MRN: {mrn} | Attending Physician: {doc_name}. "
                    f"Hospital Course: Patient admitted to Medical Ward for acute stabilization and supportive inpatient care. "
                    f"Discharge Vitals: BP {bp_sys}/{bp_dia} mmHg, HR {int(rng.integers(64, 92))} bpm, SpO2 {int(rng.integers(95, 99))}%. "
                    f"Condition at Discharge: Stable, afebrile, tolerating oral diet. "
                    f"Discharge Medications & Follow-up: Continue outpatient regimen and return to clinic in 7 days."
                ),
            }
        )

        # 4. RADIOLOGY_REPORT
        modalities = [
            ("CHEST X-RAY PA AND LATERAL", "Lungs are clear bilaterally without focal consolidation, pneumothorax, or pleural effusion. Cardiothoracic ratio normal."),
            ("CT ABDOMEN AND PELVIS WITH CONTRAST", "Liver, spleen, pancreas, and kidneys demonstrate normal attenuation. No acute appendicitis, bowel obstruction, or free fluid."),
            ("MRI BRAIN WITHOUT CONTRAST", "Normal cerebral parenchyma without acute infarct, hemorrhage, or mass effect. Ventricles are symmetric."),
            ("ULTRASOUND ABDOMINAL", "Gallbladder normal without cholelithiasis or wall thickening. Common bile duct measures 4 mm."),
        ]
        mod, finding = modalities[idx % len(modalities)]
        records.append(
            {
                "document_type": "RADIOLOGY_REPORT",
                "text": (
                    f"DIAGNOSTIC RADIOLOGY IMAGING REPORT | Exam Date: {dt} | Modality: {mod} | "
                    f"Patient Name: {patient} | MRN: {mrn} | Interpreting Radiologist: {doc_name}. "
                    f"Clinical Indication: Diagnostic evaluation. Technique: Standard multiplanar imaging protocol. "
                    f"Findings: {finding} "
                    f"Impression: No acute cardiopulmonary or focal structural abnormality identified on imaging."
                ),
            }
        )

        # 5. INSURANCE_CLAIM
        billed = round(float(rng.uniform(450.0, 8900.0)), 2)
        approved = round(billed * float(rng.uniform(0.7, 0.92)), 2)
        claim_id = f"CLM-{2025}-{1000 + idx}"
        records.append(
            {
                "document_type": "INSURANCE_CLAIM",
                "text": (
                    f"HEALTHCARE INSURANCE CLAIM & EXPLANATION OF BENEFITS | Service Date: {dt} | "
                    f"Claim ID: {claim_id} | Policy Number: POL-{88000 + idx} | Patient Name: {patient} | "
                    f"MRN: {mrn} | Provider: MediCore General Hospital. "
                    f"CPT Codes: 99214, 80053, 71046 | ICD-10 Billing Code: J18.9. "
                    f"Total Billed Charges: ${billed:.2f} | Insurance Approved Amount: ${approved:.2f} | "
                    f"Patient Copay Responsibility: ${round(billed - approved, 2):.2f}. Claim Status: Adjudicated."
                ),
            }
        )

    df = pd.DataFrame(records)
    return df.sample(frac=1.0, random_state=seed).reset_index(drop=True)


def generate_resource_workload_dataset(n_rows: int = 1000, seed: int = 42) -> pd.DataFrame:
    """Generate synthetic department workload and patient flow analytics records."""
    rng = np.random.default_rng(seed)
    departments = [
        ("Emergency", 30, 1.5, 45.0),
        ("ICU", 24, 1.2, 12.0),
        ("General Medicine", 48, 4.5, 25.0),
        ("Cardiology", 28, 3.0, 20.0),
        ("Surgery", 32, 3.0, 30.0),
        ("Pediatrics", 26, 3.5, 22.0),
        ("Orthopedics", 22, 4.0, 28.0),
    ]

    rows: list[dict[str, float | int | str]] = []
    for i in range(n_rows):
        dept, beds, target_ratio, base_wait = departments[i % len(departments)]
        occ_ratio = float(np.clip(rng.beta(4.0, 2.2), 0.25, 1.0))
        occupied_beds = int(round(beds * occ_ratio))
        incoming_queue = int(rng.poisson(max(1.0, occ_ratio * 8.0)))
        current_patients = occupied_beds + incoming_queue
        ideal_nurses = max(1, int(np.ceil(current_patients / target_ratio)))
        nurses_on_duty = max(1, ideal_nurses + int(rng.integers(-2, 3)))
        doctors_on_duty = max(1, int(np.ceil(nurses_on_duty / 2.5)))
        wait_minutes = round(
            float(np.clip(base_wait * (0.6 + occ_ratio) + incoming_queue * 2.8 + rng.normal(0, 6), 5.0, 240.0)),
            1,
        )
        nurse_deficit = max(0.0, (current_patients / max(nurses_on_duty, 1)) - target_ratio)
        bottleneck_score = round(
            float(
                np.clip(
                    40.0 * occ_ratio
                    + 20.0 * min(1.0, incoming_queue / 12.0)
                    + 20.0 * min(1.0, wait_minutes / 90.0)
                    + 20.0 * min(1.0, nurse_deficit / 3.0),
                    0.0,
                    100.0,
                )
            ),
            2,
        )
        rows.append(
            {
                "department_name": dept,
                "allocated_beds": beds,
                "occupied_beds": occupied_beds,
                "incoming_queue": incoming_queue,
                "current_patients": current_patients,
                "nurses_on_duty": nurses_on_duty,
                "doctors_on_duty": doctors_on_duty,
                "avg_wait_minutes": wait_minutes,
                "bed_utilization_pct": round((occupied_beds / beds) * 100.0, 2),
                "bottleneck_score": bottleneck_score,
            }
        )
    return pd.DataFrame(rows)

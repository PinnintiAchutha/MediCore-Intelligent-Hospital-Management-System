"""Statistical distribution, reproducibility, calibration, and edge-case tests for local AI/ML."""
from __future__ import annotations

import numpy as np
import pytest
from app.datasets.synthetic_generators import (
    DOCUMENT_CATEGORIES,
    MEDICINE_CATEGORIES,
    generate_admission_dataset,
    generate_medical_document_corpus,
    generate_medicine_demand_dataset,
    generate_noshow_dataset,
)
from app.services.analytics_insights import (
    PharmacyAbcRequest,
    PharmacySkuInput,
    SurgeSimulationRequest,
    analyze_pharmacy_abc_ved,
    simulate_hospital_surge,
)
from app.services.ocr_intelligence import process_document_ocr


def test_admission_dataset_schema_reproducibility_and_bounds():
    df1 = generate_admission_dataset(n_days=365, seed=101)
    df2 = generate_admission_dataset(n_days=365, seed=101)
    df3 = generate_admission_dataset(n_days=365, seed=202)

    assert len(df1) == 365
    assert df1.equals(df2)
    assert not df1.equals(df3)

    expected_cols = {
        "date",
        "day_of_week",
        "month",
        "season_index",
        "flu_index",
        "holiday_flag",
        "er_arrivals",
        "daily_admissions",
        "occupied_beds",
        "bed_occupancy_pct",
    }
    assert expected_cols.issubset(set(df1.columns))
    assert (df1["daily_admissions"] > 0).all()
    assert (df1["occupied_beds"] >= 0).all()
    assert (df1["bed_occupancy_pct"] >= 0.0).all()
    assert (df1["bed_occupancy_pct"] <= 100.0).all()


def test_noshow_dataset_class_balance_and_feature_correlations():
    df = generate_noshow_dataset(n_rows=1500, seed=77)
    assert len(df) == 1500
    assert set(df["no_show"].unique()).issubset({0, 1})
    noshow_rate = float(df["no_show"].mean())
    assert 0.08 <= noshow_rate <= 0.45

    assert (df["lead_time_days"] >= 0).all()
    assert (df["previous_noshows"] >= 0).all()
    assert (df["age"] >= 0).all()

    corr_prev = np.corrcoef(df["previous_noshows"], df["no_show"])[0, 1]
    assert corr_prev > 0.05


def test_medicine_dataset_categories_and_non_negative_consumption():
    df = generate_medicine_demand_dataset(n_rows=1200, seed=55)
    assert len(df) == 1200
    assert set(df["medicine_category"].unique()).issubset(set(MEDICINE_CATEGORIES))
    assert (df["units_consumed"] >= 0).all()


def test_document_dataset_categories_and_nonempty_text():
    df = generate_medical_document_corpus(seed=33)
    assert len(df) == 70 * len(DOCUMENT_CATEGORIES)
    assert set(df["document_type"].unique()) == set(DOCUMENT_CATEGORIES)
    assert df["text"].str.len().min() > 20


@pytest.mark.parametrize(
    "multiplier,expected_higher_occ",
    [
        (1.0, False),
        (1.6, True),
    ],
)
def test_capacity_surge_simulator_monotonic_pressure(multiplier: float, expected_higher_occ: bool):
    base = simulate_hospital_surge(
        SurgeSimulationRequest(
            baseline_occupied_beds=140,
            total_licensed_beds=200,
            surge_multiplier=1.0,
        )
    )
    sim = simulate_hospital_surge(
        SurgeSimulationRequest(
            baseline_occupied_beds=140,
            total_licensed_beds=200,
            surge_multiplier=multiplier,
        )
    )
    if expected_higher_occ:
        assert sim.surge_occupancy_pct > base.surge_occupancy_pct
        assert sim.bed_capacity_gap >= base.bed_capacity_gap
    else:
        assert sim.surge_occupancy_pct == base.surge_occupancy_pct


def test_capacity_surge_simulator_handles_full_occupancy_and_mitigation_plan():
    res = simulate_hospital_surge(
        SurgeSimulationRequest(
            baseline_occupied_beds=190,
            total_licensed_beds=200,
            surge_multiplier=1.4,
            nurses_available=30,
        )
    )
    assert res.surge_occupancy_pct >= 100.0
    assert res.bed_capacity_gap > 0
    assert res.nurse_staffing_gap > 0
    assert len(res.mitigation_plan) >= 2


def test_pharmacy_abc_ved_classification_partitioning_and_matrix():
    req = PharmacyAbcRequest(
        items=[
            PharmacySkuInput(
                sku="V1",
                name="Epinephrine",
                unit_cost=500,
                annual_usage_units=1000,
                criticality="VITAL",
                requires_cold_chain=True,
                current_stock=5,
            ),
            PharmacySkuInput(
                sku="E1",
                name="Amoxicillin",
                unit_cost=15,
                annual_usage_units=800,
                criticality="ESSENTIAL",
                current_stock=500,
            ),
            PharmacySkuInput(
                sku="D1",
                name="Multivitamin",
                unit_cost=2,
                annual_usage_units=200,
                criticality="DESIRABLE",
                current_stock=500,
            ),
        ]
    )
    res = analyze_pharmacy_abc_ved(req)
    assert res.total_items == 3
    by_sku = {row["sku"]: row for row in res.classified_items}
    assert by_sku["V1"]["abc_class"] == "A"
    assert by_sku["V1"]["criticality"] == "VITAL"
    assert by_sku["D1"]["abc_class"] == "C"
    assert any(item["sku"] == "V1" for item in res.high_risk_items)


def test_pharmacy_abc_ved_empty_catalog_safe():
    res = analyze_pharmacy_abc_ved(PharmacyAbcRequest(items=[]))
    assert res.total_items == 0
    assert res.classified_items == []


@pytest.mark.parametrize(
    "sample_text,expected_category_hint",
    [
        (
            b"COMPLETE BLOOD COUNT\nHemoglobin: 11.4 g/dL\nWBC: 12.4 x10^9/L\nPlatelets: 245 x10^9/L",
            "LAB_REPORT",
        ),
        (
            b"Rx PRESCRIPTION\nTab Amoxicillin 500mg TID x 7 days\nTab Paracetamol 650mg PRN",
            "PRESCRIPTION",
        ),
        (
            b"DISCHARGE SUMMARY\nAdmitted: 2026-11-01 Discharged: 2026-11-05\nHospital Course: Stable",
            "DISCHARGE_SUMMARY",
        ),
    ],
)
def test_ocr_intelligence_handles_clean_clinical_text_documents(sample_text: bytes, expected_category_hint: str):
    out = process_document_ocr(
        file_bytes=sample_text,
        filename=f"{expected_category_hint.lower()}.txt",
        content_type="text/plain",
    )
    assert out.predicted_document_type in DOCUMENT_CATEGORIES
    assert len(out.extracted_text) > 15
    assert out.safety.human_review_required is True


def test_ocr_intelligence_handles_minimal_unstructured_input_gracefully():
    out = process_document_ocr(
        file_bytes=b"Patient note unreadable smudge",
        filename="note.txt",
        content_type="text/plain",
    )
    assert out.predicted_document_type in DOCUMENT_CATEGORIES
    assert out.classification_confidence >= 0.0

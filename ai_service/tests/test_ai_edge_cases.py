"""Parameterized edge-case and regression tests for MediCore AI/ML & OCR service."""
from __future__ import annotations

import pytest
from app.datasets.synthetic_generators import DOCUMENT_CATEGORIES
from app.main import app
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.mark.parametrize("horizon_days", [7, 14, 21, 30])
def test_admission_forecast_horizons_and_bed_occupancy_bounds(client: TestClient, horizon_days: int) -> None:
    resp = client.post(
        "/api/v1/ai/forecast/admissions",
        json={"horizon_days": horizon_days, "total_beds": 200, "current_occupied_beds": 150},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["forecasts"]) == horizon_days
    for day in data["forecasts"]:
        assert day["predicted_admissions"] >= 0
        assert 0.0 <= day["predicted_bed_occupancy_pct"] <= 100.0
    assert data["safety"]["diagnoses_patients"] is False


def test_admission_forecast_flags_high_occupancy_alert(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/ai/forecast/admissions",
        json={"horizon_days": 7, "total_beds": 100, "current_occupied_beds": 95},
    )
    assert resp.status_code == 200
    assert len(resp.json()["high_occupancy_alert_days"]) >= 1


@pytest.mark.parametrize(
    "lead_time,prior_noshows,sms_sent",
    [
        (1, 0, True),
        (7, 1, True),
        (21, 3, False),
        (45, 5, False),
    ],
)
def test_noshow_prediction_probability_and_risk_tier(
    client: TestClient, lead_time: int, prior_noshows: int, sms_sent: bool
) -> None:
    resp = client.post(
        "/api/v1/ai/predict/noshow",
        json={
            "lead_time_days": lead_time,
            "age": 35,
            "previous_noshows": prior_noshows,
            "previous_visits": 5,
            "distance_km": 12.0,
            "sms_reminder_sent": sms_sent,
            "is_monday": True,
            "morning_slot": True,
            "rain_indicator": False,
            "insurance_active": True,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert 0.0 <= body["no_show_probability"] <= 1.0
    assert body["risk_tier"] in {"LOW", "MEDIUM", "HIGH"}
    assert body["safety"]["prescribes_medications"] is False


@pytest.mark.parametrize(
    "category,current_stock",
    [
        ("ANTIBIOTIC", 50),
        ("ANALGESIC", 500),
        ("CARDIOVASCULAR", 120),
        ("RESPIRATORY", 20),
        ("ANTIDIABETIC", 1000),
    ],
)
def test_medicine_forecast_reorder_and_stockout(
    client: TestClient, category: str, current_stock: int
) -> None:
    resp = client.post(
        "/api/v1/ai/forecast/medicine",
        json={
            "medicine_name": f"Test {category}",
            "medicine_category": category,
            "current_stock_units": current_stock,
            "daily_opd_volume": 180,
            "active_ipd_count": 100,
            "prev_7d_avg_dispensed": 40.0,
            "prev_30d_avg_dispensed": 38.0,
            "horizon_days": 14,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_predicted_demand"] > 0
    assert body["suggested_reorder_quantity"] >= 0
    assert body["days_until_stockout"] is None or body["days_until_stockout"] >= 0


@pytest.mark.parametrize(
    "category,sample_text",
    [
        ("LAB_REPORT", "CLINICAL PATHOLOGY LAB REPORT Hemoglobin 13.4 g/dL WBC 7.2 Fasting Glucose 102 mg/dL MRN-1001"),
        ("PRESCRIPTION", "OUTPATIENT PRESCRIPTION RX Amoxicillin 500mg Capsule Take one tablet twice daily for 7 days"),
        ("DISCHARGE_SUMMARY", "INPATIENT DISCHARGE SUMMARY Admitted 2026-01-02 Discharged stable Home medications follow up in OPD"),
        ("RADIOLOGY_REPORT", "RADIOLOGY CT CHEST IMAGING REPORT Findings normal pulmonary vasculature Impression no acute PE"),
        ("INSURANCE_CLAIM", "HEALTH INSURANCE CLAIM ADJUDICATION Policy POL-9911 Claimed Amount 25000 Approved Amount 22000"),
    ],
)
def test_ocr_text_document_classification_all_categories(
    client: TestClient, category: str, sample_text: str
) -> None:
    resp = client.post(
        "/api/v1/ai/ocr/extract",
        files={"file": (f"{category.lower()}.txt", sample_text.encode("utf-8"), "text/plain")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["predicted_document_type"] in DOCUMENT_CATEGORIES
    assert body["predicted_document_type"] == category
    assert 0.0 <= body["classification_confidence"] <= 1.0


def test_resource_optimizer_identifies_high_utilization_bottleneck(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/ai/optimize/resources",
        json={
            "hospital_name": "Test Hospital",
            "departments": [
                {
                    "department_name": "Emergency",
                    "current_patients": 45,
                    "incoming_queue": 15,
                    "allocated_beds": 20,
                    "occupied_beds": 19,
                    "nurses_on_duty": 5,
                    "doctors_on_duty": 3,
                    "avg_wait_minutes": 65.0,
                    "acuity_level": "CRITICAL",
                },
                {
                    "department_name": "Dermatology",
                    "current_patients": 6,
                    "incoming_queue": 1,
                    "allocated_beds": 10,
                    "occupied_beds": 2,
                    "nurses_on_duty": 4,
                    "doctors_on_duty": 3,
                    "avg_wait_minutes": 10.0,
                    "acuity_level": "LOW",
                },
            ],
        },
    )
    assert resp.status_code == 200
    recs = resp.json()["department_analyses"]
    assert len(recs) == 2
    ed = next(d for d in recs if d["department_name"] == "Emergency")
    derm = next(d for d in recs if d["department_name"] == "Dermatology")
    assert ed["bottleneck_score"] > derm["bottleneck_score"]

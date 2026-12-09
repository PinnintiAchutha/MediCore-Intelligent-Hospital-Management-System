"""Tests for model calibration diagnostics, FastAPI endpoints, and security token validation."""
from __future__ import annotations

from app.services.model_calibration import compute_model_diagnostics_report


def test_offline_model_calibration_report_bounds():
    report = compute_model_diagnostics_report()
    assert report["status"] == "VERIFIED_OFFLINE"
    models = report["models"]
    assert models["admission_forecaster"]["validation_mae"] >= 0.0
    assert models["admission_forecaster"]["validation_r2"] > 0.3
    assert 0.5 <= models["noshow_classifier"]["validation_accuracy"] <= 1.0
    assert 0.0 <= models["noshow_classifier"]["brier_score"] <= 0.35
    assert models["medicine_forecaster"]["validation_mae"] >= 0.0
    assert models["doc_classifier"]["validation_accuracy"] >= 0.85
    assert report["safety"]["human_review_required"] is True


def test_fastapi_diagnostics_surge_and_pharmacy_abc_endpoints(ai_client):
    diag = ai_client.get("/api/v1/ai/models/diagnostics")
    assert diag.status_code == 200
    assert diag.json()["status"] == "VERIFIED_OFFLINE"

    surge = ai_client.post(
        "/api/v1/ai/analytics/surge-simulator",
        json={
            "hospital_name": "MediCore General",
            "baseline_occupied_beds": 180,
            "total_licensed_beds": 200,
            "surge_multiplier": 1.3,
            "nurses_available": 40,
        },
    )
    assert surge.status_code == 200
    body = surge.json()
    assert body["projected_surge_patients"] == 234
    assert body["bed_capacity_gap"] == 34
    assert body["safety"]["is_decision_support_only"] is True

    abc = ai_client.post(
        "/api/v1/ai/analytics/pharmacy-abc",
        json={
            "items": [
                {
                    "sku": "V-1",
                    "name": "Norepinephrine",
                    "annual_usage_units": 500,
                    "unit_cost": 400.0,
                    "criticality": "VITAL",
                    "requires_cold_chain": True,
                    "current_stock": 2,
                }
            ]
        },
    )
    assert abc.status_code == 200
    assert abc.json()["total_items"] == 1
    assert len(abc.json()["high_risk_items"]) == 1

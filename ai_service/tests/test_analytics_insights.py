"""Tests for AI Surge Simulator and Pharmacy ABC/VED Risk endpoints."""
from __future__ import annotations

import pytest
from app.main import app
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.mark.parametrize("multiplier", [1.0, 1.25, 1.5, 2.0])
def test_surge_simulator_scales_capacity_and_staffing(client: TestClient, multiplier: float) -> None:
    resp = client.post(
        "/api/v1/ai/analytics/surge-simulator",
        json={
            "hospital_name": "MediCore Central",
            "baseline_occupied_beds": 150,
            "total_licensed_beds": 200,
            "surge_multiplier": multiplier,
            "nurses_available": 35,
            "target_patients_per_nurse": 4.0,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["projected_surge_patients"] == int(round(150 * multiplier))
    assert data["safety"]["diagnoses_patients"] is False
    if multiplier >= 1.5:
        assert data["bed_capacity_gap"] > 0
        assert data["nurse_staffing_gap"] > 0


def test_pharmacy_abc_ved_endpoint(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/ai/analytics/pharmacy-abc",
        json={
            "items": [
                {"sku": "V-01", "name": "Insulin Glargine", "annual_usage_units": 3650, "unit_cost": 25.0, "criticality": "VITAL", "requires_cold_chain": True, "lead_time_days": 7, "current_stock": 40},
                {"sku": "C-01", "name": "Vitamin C", "annual_usage_units": 365, "unit_cost": 1.0, "criticality": "DESIRABLE", "requires_cold_chain": False, "lead_time_days": 5, "current_stock": 500},
            ]
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_items"] == 2
    assert len(body["high_risk_items"]) >= 1
    assert body["safety"]["prescribes_medications"] is False

"""Tests for AIProxyView online/offline error handling, AIForecastRun logging, and ReportSnapshots."""
from __future__ import annotations

import httpx
import pytest
from apps.accounts.models import UserRole
from apps.analytics.models import AIForecastRun, ReportSnapshot

pytestmark = pytest.mark.django_db


def test_ai_proxy_get_handles_offline_service_with_structured_503(auth_client_for, hospital, monkeypatch):
    def fake_get(*args, **kwargs):
        raise httpx.ConnectError("Connection refused (local offline unit test)")

    monkeypatch.setattr(httpx.Client, "get", fake_get)
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    res = admin.get("/api/v1/analytics/ai-proxy/")
    assert res.status_code == 503
    assert res.data["status"] == "offline"
    assert res.data["error"] is True


def test_ai_proxy_post_persists_ai_forecast_run_when_online(auth_client_for, hospital, monkeypatch):
    class MockResponse:
        status_code = 200
        content = b'{"predicted_admissions": 44}'

        def json(self):
            return {
                "daily_forecasts": [{"day": 1, "predicted_admissions": 44}],
                "accuracy_metrics": {"mae": 2.1, "r2": 0.91},
            }

    monkeypatch.setattr(httpx.Client, "post", lambda *args, **kwargs: MockResponse())
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    res = admin.post(
        "/api/v1/analytics/ai-proxy/",
        {
            "endpoint": "forecast/admissions",
            "payload": {"horizon_days": 7, "total_beds": 200, "current_occupied_beds": 150},
            "hospital": str(hospital.id),
        },
        format="json",
    )
    assert res.status_code == 200
    assert res.data["forecast_run_id"] is not None
    assert AIForecastRun.objects.filter(hospital=hospital).exists()


def test_report_snapshot_creation_and_role_permissions(auth_client_for, hospital):
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    snap = admin.post(
        "/api/v1/analytics/reports/",
        {"hospital": str(hospital.id), "title": "Monthly Board Summary", "report_type": "EXECUTIVE"},
        format="json",
    )
    assert snap.status_code == 201
    assert ReportSnapshot.objects.filter(hospital=hospital, title="Monthly Board Summary").exists()

    # Patient role cannot access AI proxy or report snapshots
    pt = auth_client_for(UserRole.PATIENT, hospital)
    assert pt.get("/api/v1/analytics/ai-proxy/").status_code == 403
    assert pt.get("/api/v1/analytics/reports/").status_code == 403

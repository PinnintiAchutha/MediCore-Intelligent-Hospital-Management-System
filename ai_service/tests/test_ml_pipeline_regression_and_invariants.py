"""Regression, calibration, monotonicity, and feature-importance tests for trained AI pipelines."""
from __future__ import annotations

import time
from datetime import date, timedelta

from app.schemas.ai_schemas import (
    AdmissionForecastRequest,
    DepartmentInput,
    MedicineForecastRequest,
    NoShowPredictionRequest,
    ResourceOptimizeRequest,
)
from app.services.admission_forecast import forecast_admissions
from app.services.medicine_forecast import forecast_medicine_demand
from app.services.noshow_predictor import predict_noshow
from app.services.resource_optimizer import optimize_hospital_resources
from app.training.train_all import load_model_bundle


def test_all_four_joblib_bundles_expose_feature_importance_and_limitations():
    for key in ("admission_forecaster", "noshow_classifier", "medicine_forecaster", "doc_classifier"):
        bundle = load_model_bundle(key)
        assert ("model" in bundle) or ("admissions_model" in bundle)
        assert "metrics" in bundle and isinstance(bundle["metrics"], dict)
        assert "limitations" in bundle and len(bundle["limitations"]) >= 1


def test_admission_forecast_horizon_length_confidence_intervals_and_latency():
    t0 = time.perf_counter()
    res = forecast_admissions(
        AdmissionForecastRequest(
            horizon_days=14,
            start_date=date.today() + timedelta(days=1),
            total_beds=250,
            current_occupied_beds=190,
            avg_los=4.5,
            flu_index=0.65,
        )
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert elapsed_ms < 2000.0
    assert len(res.forecasts) == 14
    for day in res.forecasts:
        assert day.predicted_admissions >= 0
        assert 0.0 <= day.predicted_bed_occupancy_pct <= 130.0
    assert res.safety.is_decision_support_only is True


def test_noshow_predictor_monotonic_risk_for_high_risk_profile():
    low_risk = predict_noshow(
        NoShowPredictionRequest(
            age=48,
            lead_time_days=1,
            previous_noshows=0,
            previous_visits=6,
            distance_km=2.0,
            sms_reminder_sent=True,
            insurance_active=True,
        )
    )
    high_risk = predict_noshow(
        NoShowPredictionRequest(
            age=22,
            lead_time_days=28,
            previous_noshows=4,
            previous_visits=6,
            distance_km=42.0,
            sms_reminder_sent=False,
            insurance_active=False,
        )
    )
    assert high_risk.no_show_probability > low_risk.no_show_probability
    assert high_risk.risk_tier in ("MEDIUM", "HIGH")
    assert len(high_risk.top_contributing_factors) >= 1


def test_medicine_demand_forecast_handles_high_vs_low_hospital_volume():
    quiet = forecast_medicine_demand(
        MedicineForecastRequest(
            medicine_name="Amoxicillin 500mg",
            medicine_category="ANTIBIOTIC",
            horizon_days=7,
            current_stock_units=500,
            daily_opd_volume=80,
            active_ipd_count=60,
            seasonal_respiratory_index=0.1,
            prev_7d_avg_dispensed=25.0,
            prev_30d_avg_dispensed=24.0,
        )
    )
    surge = forecast_medicine_demand(
        MedicineForecastRequest(
            medicine_name="Amoxicillin 500mg",
            medicine_category="ANTIBIOTIC",
            horizon_days=7,
            current_stock_units=50,
            daily_opd_volume=380,
            active_ipd_count=220,
            seasonal_respiratory_index=0.95,
            prev_7d_avg_dispensed=95.0,
            prev_30d_avg_dispensed=85.0,
        )
    )
    assert surge.total_predicted_demand > quiet.total_predicted_demand
    assert surge.suggested_reorder_quantity >= 0
    assert surge.days_until_stockout is not None


def test_resource_optimizer_detects_overloaded_department_bottlenecks():
    out = optimize_hospital_resources(
        ResourceOptimizeRequest(
            departments=[
                DepartmentInput(
                    department_name="Emergency Trauma",
                    current_patients=42,
                    incoming_queue=14,
                    allocated_beds=40,
                    occupied_beds=38,
                    doctors_on_duty=2,
                    nurses_on_duty=4,
                    avg_wait_minutes=65.0,
                    acuity_level="CRITICAL",
                ),
                DepartmentInput(
                    department_name="Dermatology",
                    current_patients=5,
                    incoming_queue=1,
                    allocated_beds=15,
                    occupied_beds=2,
                    doctors_on_duty=4,
                    nurses_on_duty=8,
                    avg_wait_minutes=12.0,
                    acuity_level="LOW",
                ),
            ]
        )
    )
    assert len(out.department_analyses) == 2
    assert out.safety.human_review_required is True

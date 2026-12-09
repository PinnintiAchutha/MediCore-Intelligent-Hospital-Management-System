"""Pharmacy medicine consumption and reorder forecasting service."""

from __future__ import annotations

import math
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from app.schemas.ai_schemas import (
    DailyMedicineForecast,
    FeatureImportanceItem,
    MedicineForecastRequest,
    MedicineForecastResponse,
)
from app.services.guardrails import build_safety_disclaimer
from app.training.train_all import load_model_bundle


def forecast_medicine_demand(
    request: MedicineForecastRequest,
    model_dir: Path | None = None,
) -> MedicineForecastResponse:
    """Forecast 1-30 day medicine unit demand, stockout horizon, and reorder quantity."""
    bundle = load_model_bundle("medicine_forecaster", model_dir=model_dir)
    model = bundle["model"]
    features: list[str] = bundle["features"]

    start_dt = request.start_date or date.today()
    rolling_7d = float(request.prev_7d_avg_dispensed)
    rolling_30d = float(request.prev_30d_avg_dispensed)
    remaining_stock = float(request.current_stock_units)

    forecasts: list[DailyMedicineForecast] = []
    total_demand = 0.0

    for offset in range(request.horizon_days):
        cur_dt = start_dt + timedelta(days=offset)
        dow = cur_dt.weekday()
        # Weekend OPD volume tends to be lower
        adj_opd = int(round(request.daily_opd_volume * (0.72 if dow >= 5 else 1.0)))

        row = pd.DataFrame(
            [
                {
                    "medicine_category": request.medicine_category,
                    "daily_opd_volume": adj_opd,
                    "active_ipd_count": request.active_ipd_count,
                    "seasonal_respiratory_index": request.seasonal_respiratory_index,
                    "prev_7d_avg_dispensed": rolling_7d,
                    "prev_30d_avg_dispensed": rolling_30d,
                    "day_of_week": dow,
                }
            ]
        )[features]

        pred_units = round(max(1.0, float(model.predict(row)[0])), 1)
        total_demand += pred_units
        remaining_stock = max(0.0, round(remaining_stock - pred_units, 1))

        # Smoothly update rolling averages for multi-day horizon
        rolling_7d = round((6.0 * rolling_7d + pred_units) / 7.0, 2)
        rolling_30d = round((29.0 * rolling_30d + pred_units) / 30.0, 2)

        forecasts.append(
            DailyMedicineForecast(
                date=cur_dt.isoformat(),
                day_of_week=dow,
                predicted_units=pred_units,
                projected_remaining_stock=remaining_stock,
            )
        )

    total_demand = round(total_demand, 1)
    avg_daily = round(total_demand / max(request.horizon_days, 1), 2)
    days_until_stockout = (
        round(request.current_stock_units / avg_daily, 1) if avg_daily > 0 else None
    )

    target_cover_units = total_demand + (avg_daily * request.safety_stock_days)
    shortfall = max(0.0, target_cover_units - request.current_stock_units)
    reorder_recommended = bool(
        shortfall > 0
        or (days_until_stockout is not None and days_until_stockout <= request.horizon_days)
    )
    suggested_reorder_qty = int(math.ceil(shortfall)) if reorder_recommended else 0

    return MedicineForecastResponse(
        medicine_name=request.medicine_name,
        medicine_category=request.medicine_category,
        horizon_days=request.horizon_days,
        current_stock_units=request.current_stock_units,
        total_predicted_demand=total_demand,
        avg_daily_demand=avg_daily,
        days_until_stockout=days_until_stockout,
        reorder_recommended=reorder_recommended,
        suggested_reorder_quantity=suggested_reorder_qty,
        forecasts=forecasts,
        model_metrics=bundle["metrics"],
        feature_importances=[FeatureImportanceItem(**item) for item in bundle["feature_importances"]],
        limitations=bundle["limitations"],
        safety=build_safety_disclaimer(
            "Medicine demand forecasts support pharmacy inventory planning only and do not authorize dispensing."
        ),
    )

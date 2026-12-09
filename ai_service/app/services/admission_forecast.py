"""Hospital admission and bed occupancy forecasting service."""

from __future__ import annotations

import math
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from app.schemas.ai_schemas import (
    AdmissionForecastRequest,
    AdmissionForecastResponse,
    DailyAdmissionForecast,
    FeatureImportanceItem,
)
from app.services.guardrails import build_safety_disclaimer
from app.training.train_all import load_model_bundle

HIGH_OCCUPANCY_THRESHOLD_PCT = 85.0
CRITICAL_OCCUPANCY_THRESHOLD_PCT = 92.0


def forecast_admissions(
    request: AdmissionForecastRequest,
    model_dir: Path | None = None,
) -> AdmissionForecastResponse:
    """Forecast 1-30 days of hospital admissions and bed occupancy percentages."""
    bundle = load_model_bundle("admission_forecaster", model_dir=model_dir)
    adm_model = bundle["admissions_model"]
    occ_model = bundle["occupancy_model"]
    features: list[str] = bundle["features"]

    start_dt = request.start_date or date.today()
    holiday_set = set(request.holiday_dates)
    total_beds = max(request.total_beds, 1)
    running_occupied = float(min(request.current_occupied_beds, total_beds))

    feature_rows: list[dict[str, float | int]] = []
    dates_list: list[date] = []
    er_list: list[int] = []

    for offset in range(request.horizon_days):
        cur_dt = start_dt + timedelta(days=offset)
        dow = cur_dt.weekday()
        day_of_year = cur_dt.timetuple().tm_yday
        season_index = round(0.5 + 0.4 * math.cos(2.0 * math.pi * (day_of_year - 15) / 365.0), 4)
        holiday_flag = 1 if cur_dt in holiday_set else 0

        er_est = int(
            round(
                42.0
                + 16.0 * request.flu_index
                + 8.0 * season_index
                + (5.0 if dow == 0 else 0.0)
                + (4.0 if dow >= 5 else 0.0)
                + 6.0 * holiday_flag
            )
        )
        # Scale ER arrivals roughly to hospital size relative to 200-bed reference
        scaled_er_est = max(5, int(round(er_est * (total_beds / 200.0))))
        dates_list.append(cur_dt)
        er_list.append(scaled_er_est)
        feature_rows.append(
            {
                "day_of_week": dow,
                "month": cur_dt.month,
                "season_index": season_index,
                "flu_index": request.flu_index,
                "holiday_flag": holiday_flag,
                "er_arrivals": er_est,  # model trained on 200-bed reference scale
                "avg_los": request.avg_los,
            }
        )

    x_df = pd.DataFrame(feature_rows)[features]
    raw_adm_preds = adm_model.predict(x_df)
    raw_occ_preds = occ_model.predict(x_df)

    forecasts: list[DailyAdmissionForecast] = []
    alert_days: list[str] = []
    scale_factor = total_beds / 200.0

    for idx, cur_dt in enumerate(dates_list):
        pred_admissions = max(1, int(round(float(raw_adm_preds[idx]) * scale_factor)))
        discharges = running_occupied / max(request.avg_los, 1.0)
        running_occupied = min(float(total_beds), max(0.0, running_occupied + pred_admissions - discharges))
        trajectory_occ_pct = (running_occupied / total_beds) * 100.0
        model_occ_pct = float(raw_occ_preds[idx])

        # Anchor early days smoothly on actual occupancy and blend with ML occupancy forecast
        weight_model = min(0.65, 0.20 + 0.03 * (idx + 1))
        blended_occ_pct = round(
            min(100.0, max(0.0, (1.0 - weight_model) * trajectory_occ_pct + weight_model * model_occ_pct)),
            2,
        )
        pred_occupied_beds = min(total_beds, max(0, int(round((blended_occ_pct / 100.0) * total_beds))))
        is_alert = blended_occ_pct > HIGH_OCCUPANCY_THRESHOLD_PCT
        if blended_occ_pct >= CRITICAL_OCCUPANCY_THRESHOLD_PCT:
            alert_level = "CRITICAL"
        elif is_alert:
            alert_level = "ELEVATED"
        else:
            alert_level = "NORMAL"

        iso_dt = cur_dt.isoformat()
        if is_alert:
            alert_days.append(iso_dt)

        forecasts.append(
            DailyAdmissionForecast(
                date=iso_dt,
                day_of_week=cur_dt.weekday(),
                predicted_admissions=pred_admissions,
                predicted_er_arrivals=er_list[idx],
                predicted_occupied_beds=pred_occupied_beds,
                predicted_bed_occupancy_pct=blended_occ_pct,
                high_occupancy_alert=is_alert,
                alert_level=alert_level,
            )
        )

    peak_occ = max((f.predicted_bed_occupancy_pct for f in forecasts), default=0.0)
    avg_adm = round(
        sum(f.predicted_admissions for f in forecasts) / max(len(forecasts), 1),
        2,
    )

    return AdmissionForecastResponse(
        horizon_days=request.horizon_days,
        total_beds=total_beds,
        high_occupancy_threshold_pct=HIGH_OCCUPANCY_THRESHOLD_PCT,
        high_occupancy_alert_days=alert_days,
        peak_occupancy_pct=peak_occ,
        avg_predicted_admissions=avg_adm,
        forecasts=forecasts,
        model_metrics=bundle["metrics"],
        feature_importances=[FeatureImportanceItem(**item) for item in bundle["feature_importances"]],
        limitations=bundle["limitations"],
        safety=build_safety_disclaimer(
            "Bed occupancy forecasts support capacity planning and staffing escalation only."
        ),
    )

"""Appointment no-show probability and outreach intervention service."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import pandas as pd

from app.schemas.ai_schemas import (
    ContributingFactor,
    FeatureImportanceItem,
    NoShowPredictionRequest,
    NoShowPredictionResponse,
)
from app.services.guardrails import build_safety_disclaimer
from app.training.train_all import load_model_bundle


def _classify_factor_impact(
    feature: str, value: float | int | bool
) -> Literal["INCREASES_RISK", "DECREASES_RISK", "NEUTRAL"]:
    """Determine clinical/operational direction of a feature value on no-show risk."""
    if feature == "previous_noshows":
        return "INCREASES_RISK" if float(value) >= 1 else "DECREASES_RISK"
    if feature == "lead_time_days":
        if float(value) >= 14:
            return "INCREASES_RISK"
        if float(value) <= 3:
            return "DECREASES_RISK"
        return "NEUTRAL"
    if feature == "sms_reminder_sent":
        return "DECREASES_RISK" if bool(value) else "INCREASES_RISK"
    if feature == "distance_km":
        if float(value) >= 20.0:
            return "INCREASES_RISK"
        if float(value) <= 5.0:
            return "DECREASES_RISK"
        return "NEUTRAL"
    if feature == "previous_visits":
        return "DECREASES_RISK" if float(value) >= 3 else "INCREASES_RISK"
    if feature == "insurance_active":
        return "DECREASES_RISK" if bool(value) else "INCREASES_RISK"
    if feature == "rain_indicator":
        return "INCREASES_RISK" if bool(value) else "NEUTRAL"
    if feature == "is_monday":
        return "INCREASES_RISK" if bool(value) else "NEUTRAL"
    if feature == "morning_slot":
        return "DECREASES_RISK" if bool(value) else "NEUTRAL"
    if feature == "age":
        if float(value) < 30:
            return "INCREASES_RISK"
        if float(value) >= 55:
            return "DECREASES_RISK"
        return "NEUTRAL"
    return "NEUTRAL"


def _build_interventions(
    req: NoShowPredictionRequest, risk_tier: Literal["LOW", "MEDIUM", "HIGH"]
) -> list[str]:
    """Generate actionable scheduling outreach recommendations without punitive bias."""
    interventions: list[str] = []
    if not req.sms_reminder_sent:
        interventions.append("Send automated SMS and WhatsApp/portal appointment reminder immediately.")
    if risk_tier == "HIGH":
        interventions.append("Schedule a 24-hour prior human confirmation call from reception.")
        interventions.append("Offer flexible rescheduling or telehealth visit conversion if travel is a barrier.")
    elif risk_tier == "MEDIUM":
        interventions.append("Send a 48-hour and 24-hour two-way confirmation SMS reminder.")
    else:
        interventions.append("Standard automated 24-hour reminder is sufficient.")

    if req.distance_km >= 20.0 or req.rain_indicator:
        interventions.append("Share clinic transit directions or offer telehealth alternative due to distance/weather.")
    if req.lead_time_days >= 21:
        interventions.append("Send a mid-interval check-in message 7 days before the appointment.")
    if not req.insurance_active:
        interventions.append("Provide pre-visit financial counseling or estimated self-pay fee transparency.")
    return interventions


def predict_noshow(
    request: NoShowPredictionRequest,
    model_dir: Path | None = None,
) -> NoShowPredictionResponse:
    """Predict appointment no-show probability, risk tier, top factors, and interventions."""
    bundle = load_model_bundle("noshow_classifier", model_dir=model_dir)
    clf = bundle["model"]
    features: list[str] = bundle["features"]

    row = {
        "lead_time_days": request.lead_time_days,
        "age": request.age,
        "previous_noshows": request.previous_noshows,
        "previous_visits": request.previous_visits,
        "distance_km": request.distance_km,
        "sms_reminder_sent": int(request.sms_reminder_sent),
        "is_monday": int(request.is_monday),
        "morning_slot": int(request.morning_slot),
        "rain_indicator": int(request.rain_indicator),
        "insurance_active": int(request.insurance_active),
    }
    x_df = pd.DataFrame([row])[features]
    prob = round(float(clf.predict_proba(x_df)[0, 1]), 4)

    if prob >= 0.60:
        risk_tier: Literal["LOW", "MEDIUM", "HIGH"] = "HIGH"
    elif prob >= 0.30:
        risk_tier = "MEDIUM"
    else:
        risk_tier = "LOW"

    # Rank contributing factors combining global feature importance and active risk triggers
    ranked_factors: list[ContributingFactor] = []
    for item in bundle["feature_importances"]:
        feat = str(item["feature"])
        imp = float(item["importance"])
        val = row[feat]
        impact = _classify_factor_impact(feat, val)
        ranked_factors.append(
            ContributingFactor(
                factor=feat,
                impact=impact,
                importance=imp,
                value=val,
            )
        )

    # Prioritize active risk-increasing factors first, then by importance
    ranked_factors.sort(
        key=lambda f: (1 if f.impact == "INCREASES_RISK" else 0, f.importance),
        reverse=True,
    )

    return NoShowPredictionResponse(
        appointment_id=request.appointment_id,
        no_show_probability=prob,
        risk_tier=risk_tier,
        top_contributing_factors=ranked_factors[:5],
        recommended_interventions=_build_interventions(request, risk_tier),
        model_metrics=bundle["metrics"],
        feature_importances=[FeatureImportanceItem(**item) for item in bundle["feature_importances"]],
        limitations=bundle["limitations"],
        safety=build_safety_disclaimer(
            "No-show risk estimates are intended solely for supportive patient outreach and scheduling."
        ),
    )

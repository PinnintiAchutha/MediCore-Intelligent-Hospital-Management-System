"""Extended AI/ML operational analytics: Surge Capacity Simulator and Pharmacy ABC/VED Risk."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.schemas.ai_schemas import SafetyDisclaimer
from app.services.guardrails import build_safety_disclaimer


class SurgeSimulationRequest(BaseModel):
    hospital_name: str = "MediCore General"
    baseline_occupied_beds: int = Field(default=160, ge=0, le=5000)
    total_licensed_beds: int = Field(default=200, ge=10, le=5000)
    surge_multiplier: float = Field(default=1.25, ge=1.0, le=3.0)
    avg_length_of_stay_days: float = Field(default=4.5, ge=1.0, le=30.0)
    nurses_available: int = Field(default=42, ge=1, le=2000)
    target_patients_per_nurse: float = Field(default=4.0, ge=1.0, le=12.0)


class SurgeSimulationResponse(BaseModel):
    hospital_name: str
    projected_surge_patients: int
    bed_capacity_gap: int
    surge_occupancy_pct: float
    required_nurses: int
    nurse_staffing_gap: int
    recommended_discharge_acceleration_pct: float
    mitigation_plan: list[str]
    safety: SafetyDisclaimer


class PharmacySkuInput(BaseModel):
    sku: str
    name: str
    annual_usage_units: int = Field(ge=0)
    unit_cost: float = Field(ge=0.0)
    criticality: str = "ESSENTIAL"
    requires_cold_chain: bool = False
    lead_time_days: int = Field(default=5, ge=1, le=90)
    current_stock: int = Field(default=100, ge=0)


class PharmacyAbcRequest(BaseModel):
    items: list[PharmacySkuInput] = Field(default_factory=list)


class PharmacyAbcResponse(BaseModel):
    total_items: int
    total_annual_spend: float
    class_summary: dict[str, int]
    high_risk_items: list[dict[str, Any]]
    classified_items: list[dict[str, Any]]
    safety: SafetyDisclaimer


def simulate_hospital_surge(req: SurgeSimulationRequest) -> SurgeSimulationResponse:
    """Simulate hospital capacity and nurse staffing gaps under surge scenarios."""
    projected = int(round(req.baseline_occupied_beds * req.surge_multiplier))
    gap = max(0, projected - req.total_licensed_beds)
    occ_pct = round((projected / max(1, req.total_licensed_beds)) * 100.0, 1)
    req_nurses = max(1, int(round(projected / req.target_patients_per_nurse)))
    nurse_gap = max(0, req_nurses - req.nurses_available)
    accel_pct = round(min(40.0, (gap / max(1, projected)) * 100.0 + (req.avg_length_of_stay_days - 3.5) * 3.0), 1)
    accel_pct = max(0.0, accel_pct)

    plan = []
    if gap > 0:
        plan.append(f"Activate {gap} surge/overflow beds or convert step-down units.")
    if nurse_gap > 0:
        plan.append(f"Mobilize {nurse_gap} float/agency nurses to maintain 1:{req.target_patients_per_nurse:.0f} ratio.")
    if occ_pct >= 90.0:
        plan.append("Defer non-urgent elective surgical admissions and expedite morning discharges.")
    if not plan:
        plan.append("Current licensed capacity and nurse staffing absorb the simulated surge safely.")

    return SurgeSimulationResponse(
        hospital_name=req.hospital_name,
        projected_surge_patients=projected,
        bed_capacity_gap=gap,
        surge_occupancy_pct=occ_pct,
        required_nurses=req_nurses,
        nurse_staffing_gap=nurse_gap,
        recommended_discharge_acceleration_pct=accel_pct,
        mitigation_plan=plan,
        safety=build_safety_disclaimer("Surge simulation supports operational preparedness only."),
    )


def analyze_pharmacy_abc_ved(req: PharmacyAbcRequest) -> PharmacyAbcResponse:
    """Perform ABC spend segmentation and stockout/cold-chain risk scoring."""
    enriched: list[dict[str, Any]] = []
    total_spend = 0.0
    for item in req.items:
        annual_spend = round(item.annual_usage_units * item.unit_cost, 2)
        daily_use = item.annual_usage_units / 365.0
        days_cover = round(item.current_stock / daily_use, 1) if daily_use > 0 else 999.0
        total_spend += annual_spend
        enriched.append(
            {
                "sku": item.sku,
                "name": item.name,
                "annual_spend": annual_spend,
                "criticality": item.criticality.upper(),
                "requires_cold_chain": item.requires_cold_chain,
                "days_of_cover": days_cover,
                "lead_time_days": item.lead_time_days,
                "stockout_risk": days_cover <= item.lead_time_days * 1.5,
            }
        )

    enriched.sort(key=lambda x: x["annual_spend"], reverse=True)
    cum = 0.0
    denom = total_spend or 1.0
    counts = {"A": 0, "B": 0, "C": 0}
    high_risk: list[dict[str, Any]] = []
    for idx, row in enumerate(enriched):
        cum += row["annual_spend"]
        share = (cum / denom) * 100.0
        abc = "A" if (idx == 0 or share <= 70.0) else ("B" if share <= 90.0 else "C")
        row["abc_class"] = abc
        counts[abc] += 1
        if row["stockout_risk"] or (row["requires_cold_chain"] and row["criticality"] == "VITAL"):
            high_risk.append(row)

    return PharmacyAbcResponse(
        total_items=len(enriched),
        total_annual_spend=round(total_spend, 2),
        class_summary=counts,
        high_risk_items=high_risk,
        classified_items=enriched,
        safety=build_safety_disclaimer("Inventory analytics support procurement planning only."),
    )

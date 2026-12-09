"""Hospital department workload analytics, bottleneck scoring, and resource optimization."""

from __future__ import annotations

import math
from typing import Any, Literal

from app.datasets.synthetic_generators import generate_resource_workload_dataset
from app.schemas.ai_schemas import (
    BedReallocationSuggestion,
    DepartmentInput,
    DepartmentWorkloadAnalysis,
    ResourceOptimizeRequest,
    ResourceOptimizeResponse,
)
from app.services.guardrails import build_safety_disclaimer

TARGET_PATIENTS_PER_NURSE = {
    "CRITICAL": 1.5,
    "HIGH": 2.5,
    "MODERATE": 4.0,
    "LOW": 6.0,
}

DEFAULT_DEPARTMENTS = [
    DepartmentInput(
        department_name="Emergency",
        current_patients=34,
        incoming_queue=11,
        allocated_beds=30,
        occupied_beds=28,
        nurses_on_duty=8,
        doctors_on_duty=4,
        avg_wait_minutes=58.0,
        acuity_level="CRITICAL",
    ),
    DepartmentInput(
        department_name="ICU",
        current_patients=22,
        incoming_queue=3,
        allocated_beds=24,
        occupied_beds=22,
        nurses_on_duty=11,
        doctors_on_duty=4,
        avg_wait_minutes=15.0,
        acuity_level="CRITICAL",
    ),
    DepartmentInput(
        department_name="General Medicine",
        current_patients=36,
        incoming_queue=5,
        allocated_beds=48,
        occupied_beds=34,
        nurses_on_duty=8,
        doctors_on_duty=4,
        avg_wait_minutes=28.0,
        acuity_level="MODERATE",
    ),
    DepartmentInput(
        department_name="Surgery",
        current_patients=18,
        incoming_queue=2,
        allocated_beds=32,
        occupied_beds=16,
        nurses_on_duty=6,
        doctors_on_duty=3,
        avg_wait_minutes=22.0,
        acuity_level="HIGH",
    ),
    DepartmentInput(
        department_name="Pediatrics",
        current_patients=14,
        incoming_queue=2,
        allocated_beds=26,
        occupied_beds=12,
        nurses_on_duty=5,
        doctors_on_duty=2,
        avg_wait_minutes=18.0,
        acuity_level="LOW",
    ),
]


def _severity_from_score(score: float) -> Literal["LOW", "MODERATE", "HIGH", "CRITICAL"]:
    """Map numeric 0-100 bottleneck score to severity tier."""
    if score >= 85.0:
        return "CRITICAL"
    if score >= 65.0:
        return "HIGH"
    if score >= 35.0:
        return "MODERATE"
    return "LOW"


def optimize_hospital_resources(request: ResourceOptimizeRequest) -> ResourceOptimizeResponse:
    """Analyze department workload, compute bottlenecks, and optimize nurse & bed allocation."""
    departments = request.departments if request.departments else DEFAULT_DEPARTMENTS

    # Load synthetic operational benchmark for comparative context
    bench_df = generate_resource_workload_dataset(n_rows=1000, seed=42)
    benchmark_summary: dict[str, Any] = {
        "benchmark_records": int(len(bench_df)),
        "benchmark_mean_bed_utilization_pct": round(float(bench_df["bed_utilization_pct"].mean()), 2),
        "benchmark_mean_bottleneck_score": round(float(bench_df["bottleneck_score"].mean()), 2),
        "benchmark_mean_wait_minutes": round(float(bench_df["avg_wait_minutes"].mean()), 1),
    }

    # Step 1: Compute baseline metrics and raw nurse/bed deficits per department
    interim: list[dict[str, Any]] = []
    for dept in departments:
        beds = max(dept.allocated_beds, 1)
        occ_pct = round(min(100.0, (dept.occupied_beds / beds) * 100.0), 2)
        total_demand_patients = dept.current_patients + dept.incoming_queue
        target_ratio = TARGET_PATIENTS_PER_NURSE[dept.acuity_level]

        current_ratio_val = (
            dept.current_patients / dept.nurses_on_duty if dept.nurses_on_duty > 0 else float(dept.current_patients)
        )
        ideal_nurses = max(1, int(math.ceil(total_demand_patients / target_ratio)))
        nurse_deficit = max(0, ideal_nurses - dept.nurses_on_duty)

        # Bottleneck score (0-100) weighted across bed pressure, queue, wait time, staffing gap
        bed_pressure = min(1.0, dept.occupied_beds / beds)
        queue_pressure = min(1.0, dept.incoming_queue / max(5.0, beds * 0.35))
        wait_pressure = min(1.0, dept.avg_wait_minutes / 90.0)
        staff_pressure = min(1.0, max(0.0, current_ratio_val - target_ratio) / max(target_ratio, 1.0))

        bottleneck_score = round(
            min(
                100.0,
                38.0 * bed_pressure
                + 24.0 * queue_pressure
                + 20.0 * wait_pressure
                + 18.0 * staff_pressure,
            ),
            2,
        )

        interim.append(
            {
                "dept": dept,
                "occ_pct": occ_pct,
                "target_ratio": target_ratio,
                "current_ratio_val": current_ratio_val,
                "ideal_nurses": ideal_nurses,
                "nurse_deficit": nurse_deficit,
                "bottleneck_score": bottleneck_score,
            }
        )

    # Step 2: Allocate available float nurses greedily to highest-bottleneck deficit units
    remaining_float_nurses = request.available_float_nurses
    nurse_allocations: dict[str, int] = {item["dept"].department_name: item["dept"].nurses_on_duty for item in interim}

    for item in sorted(interim, key=lambda x: x["bottleneck_score"], reverse=True):
        if remaining_float_nurses <= 0:
            break
        deficit = item["nurse_deficit"]
        if deficit > 0:
            grant = min(deficit, remaining_float_nurses)
            name = item["dept"].department_name
            nurse_allocations[name] += grant
            remaining_float_nurses -= grant

    # Step 3: Compute bed surpluses & deficits for reallocation suggestions
    bed_allocations: dict[str, int] = {item["dept"].department_name: item["dept"].allocated_beds for item in interim}
    donors = [
        {
            "name": item["dept"].department_name,
            "surplus": max(
                0,
                item["dept"].allocated_beds
                - max(item["dept"].occupied_beds + 2, int(math.ceil(item["dept"].allocated_beds * 0.70))),
            ),
        }
        for item in interim
        if item["occ_pct"] < 65.0
    ]
    donors = [d for d in donors if d["surplus"] > 0]

    receivers = sorted(
        [
            {
                "name": item["dept"].department_name,
                "need": max(
                    0,
                    int(math.ceil((item["dept"].occupied_beds + item["dept"].incoming_queue) / 0.85))
                    - item["dept"].allocated_beds,
                ),
                "score": item["bottleneck_score"],
                "occ_pct": item["occ_pct"],
            }
            for item in interim
            if item["occ_pct"] >= 80.0 or item["bottleneck_score"] >= 65.0
        ],
        key=lambda r: r["score"],
        reverse=True,
    )

    bed_suggestions: list[BedReallocationSuggestion] = []
    remaining_surge = request.available_surge_beds

    for rec in receivers:
        need = rec["need"]
        if need <= 0:
            continue
        # First draw from low-utilization donor units
        for donor in donors:
            if need <= 0:
                break
            if donor["surplus"] <= 0 or donor["name"] == rec["name"]:
                continue
            move = min(need, donor["surplus"])
            donor["surplus"] -= move
            need -= move
            bed_allocations[donor["name"]] -= move
            bed_allocations[rec["name"]] += move
            bed_suggestions.append(
                BedReallocationSuggestion(
                    from_source=donor["name"],
                    to_department=rec["name"],
                    beds_to_reallocate=move,
                    reason=(
                        f"{rec['name']} at {rec['occ_pct']}% bed utilization "
                        f"(bottleneck {rec['score']}); {donor['name']} has spare capacity."
                    ),
                )
            )
        # Draw remaining need from surge bed pool
        if need > 0 and remaining_surge > 0:
            move = min(need, remaining_surge)
            remaining_surge -= move
            bed_allocations[rec["name"]] += move
            bed_suggestions.append(
                BedReallocationSuggestion(
                    from_source="Hospital Surge Pool",
                    to_department=rec["name"],
                    beds_to_reallocate=move,
                    reason=(
                        f"Activate surge capacity to relieve {rec['name']} "
                        f"({rec['occ_pct']}% utilization, bottleneck {rec['score']})."
                    ),
                )
            )

    # Step 4: Assemble final per-department analysis
    analyses: list[DepartmentWorkloadAnalysis] = []
    for item in interim:
        dept: DepartmentInput = item["dept"]
        name = dept.department_name
        rec_nurses = nurse_allocations[name]
        rec_beds = bed_allocations[name]
        score = item["bottleneck_score"]
        severity = _severity_from_score(score)

        actions: list[str] = []
        if rec_nurses > dept.nurses_on_duty:
            actions.append(
                f"Assign {rec_nurses - dept.nurses_on_duty} float nurse(s) to approach target 1:{item['target_ratio']} ratio."
            )
        elif item["nurse_deficit"] > 0:
            actions.append(
                f"Nurse staffing deficit of {item['ideal_nurses'] - rec_nurses} persists; request on-call nursing backup."
            )
        if rec_beds > dept.allocated_beds:
            actions.append(f"Expand bed allocation by +{rec_beds - dept.allocated_beds} bed(s) for incoming queue.")
        if dept.avg_wait_minutes >= 45.0:
            actions.append("Activate fast-track triage and expedite pending inpatient discharges.")
        if not actions:
            actions.append("Maintain current staffing and bed allocation; monitor queue every 2 hours.")

        cur_ratio_str = (
            f"1:{round(dept.current_patients / dept.nurses_on_duty, 1)}"
            if dept.nurses_on_duty > 0
            else f"0:{dept.current_patients}"
        )
        analyses.append(
            DepartmentWorkloadAnalysis(
                department_name=name,
                bed_utilization_pct=item["occ_pct"],
                current_nurse_to_patient_ratio=cur_ratio_str,
                recommended_nurse_to_patient_ratio=f"1:{item['target_ratio']}",
                recommended_nurses=rec_nurses,
                nurse_delta=rec_nurses - dept.nurses_on_duty,
                recommended_beds=rec_beds,
                bed_delta=rec_beds - dept.allocated_beds,
                bottleneck_score=score,
                bottleneck_severity=severity,
                action_items=actions,
            )
        )

    mean_bottleneck = sum(a.bottleneck_score for a in analyses) / max(len(analyses), 1)
    overall_efficiency = round(max(0.0, 100.0 - mean_bottleneck), 2)
    bottleneck_count = sum(1 for a in analyses if a.bottleneck_severity in ("HIGH", "CRITICAL"))

    staffing_summary = {
        "total_current_nurses": sum(d.nurses_on_duty for d in departments),
        "total_recommended_nurses": sum(a.recommended_nurses for a in analyses),
        "float_nurses_assigned": request.available_float_nurses - remaining_float_nurses,
        "float_nurses_remaining": remaining_float_nurses,
        "surge_beds_activated": request.available_surge_beds - remaining_surge,
        "surge_beds_remaining": remaining_surge,
    }

    limitations = [
        "Optimization heuristics rely on snapshot occupancy, wait times, and acuity tiers without real-time EHR order feeds.",
        "Bed reallocation assumes physical compatibility (e.g., telemetry/isolation equipment) verified by nursing leadership.",
        "Target nurse-to-patient ratios are baseline guidelines and must follow local regulatory and clinical acuity judgment.",
    ]

    return ResourceOptimizeResponse(
        hospital_name=request.hospital_name,
        overall_flow_efficiency_score=overall_efficiency,
        total_bottleneck_departments=bottleneck_count,
        department_analyses=analyses,
        bed_reallocation_suggestions=bed_suggestions,
        staffing_summary=staffing_summary,
        benchmark_summary=benchmark_summary,
        limitations=limitations,
        safety=build_safety_disclaimer(
            "Resource optimization suggestions assist hospital operations and require nurse/physician leadership approval."
        ),
    )

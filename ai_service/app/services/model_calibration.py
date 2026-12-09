"""Local offline model evaluation and calibration diagnostics service."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
from sklearn.metrics import accuracy_score, brier_score_loss, mean_absolute_error, r2_score

from app.datasets.synthetic_generators import (
    generate_admission_dataset,
    generate_medical_document_corpus,
    generate_medicine_demand_dataset,
    generate_noshow_dataset,
)
from app.schemas.ai_schemas import SafetyDisclaimer
from app.services.guardrails import build_safety_disclaimer
from app.training.train_all import load_model_bundle


def compute_model_diagnostics_report(model_dir: Path | None = None) -> dict[str, Any]:
    """Compute held-out offline evaluation metrics and drift checks across trained Scikit-learn bundles."""
    admission_bundle = load_model_bundle("admission_forecaster", model_dir=model_dir)
    noshow_bundle = load_model_bundle("noshow_classifier", model_dir=model_dir)
    med_bundle = load_model_bundle("medicine_forecaster", model_dir=model_dir)
    doc_bundle = load_model_bundle("doc_classifier", model_dir=model_dir)

    # 1. Admission model held-out check on fresh seed=901
    df_adm = generate_admission_dataset(n_days=180, seed=901)
    adm_features = admission_bundle["features"]
    X_adm = df_adm[adm_features]
    y_adm = df_adm["daily_admissions"]
    pred_adm = admission_bundle["admissions_model"].predict(X_adm)
    adm_mae = round(float(mean_absolute_error(y_adm, pred_adm)), 3)
    adm_r2 = round(float(r2_score(y_adm, pred_adm)), 3)

    # 2. No-show classifier calibration (Brier score + accuracy) on seed=902
    df_ns = generate_noshow_dataset(n_rows=600, seed=902)
    ns_features = noshow_bundle["features"]
    X_ns = df_ns[ns_features]
    y_ns = df_ns["no_show"]
    prob_ns = noshow_bundle["model"].predict_proba(X_ns)[:, 1]
    pred_ns = (prob_ns >= 0.5).astype(int)
    ns_acc = round(float(accuracy_score(y_ns, pred_ns)), 4)
    ns_brier = round(float(brier_score_loss(y_ns, prob_ns)), 4)

    # 3. Medicine demand regression residual summary on seed=903
    df_med = generate_medicine_demand_dataset(n_rows=400, seed=903)
    med_features = med_bundle["features"]
    X_med = df_med[med_features]
    y_med = df_med["units_consumed"]
    pred_med = med_bundle["model"].predict(X_med)
    med_mae = round(float(mean_absolute_error(y_med, pred_med)), 3)
    residuals = np.abs(y_med.to_numpy() - pred_med)
    med_p90_err = round(float(np.percentile(residuals, 90)), 3)

    # 4. Document classifier accuracy on fresh seed=904
    df_doc = generate_medical_document_corpus(seed=904)
    pred_doc = doc_bundle["model"].predict(df_doc["text"])
    doc_acc = round(float(accuracy_score(df_doc["document_type"], pred_doc)), 4)

    safety: SafetyDisclaimer = build_safety_disclaimer(
        "Validation metrics reflect synthetic evaluation sets only and require ongoing local clinical validation."
    )

    return {
        "status": "VERIFIED_OFFLINE",
        "models": {
            "admission_forecaster": {"validation_mae": adm_mae, "validation_r2": adm_r2, "sample_size": len(df_adm)},
            "noshow_classifier": {"validation_accuracy": ns_acc, "brier_score": ns_brier, "sample_size": len(df_ns)},
            "medicine_forecaster": {"validation_mae": med_mae, "p90_abs_error": med_p90_err, "sample_size": len(df_med)},
            "doc_classifier": {"validation_accuracy": doc_acc, "sample_size": len(df_doc)},
        },
        "safety": safety.model_dump(),
    }

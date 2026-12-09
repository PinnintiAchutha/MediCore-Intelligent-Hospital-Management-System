"""Local offline Scikit-learn training pipeline for all MediCore AI models."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    GradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from app.config import get_settings
from app.datasets.synthetic_generators import (
    generate_admission_dataset,
    generate_medical_document_corpus,
    generate_medicine_demand_dataset,
    generate_noshow_dataset,
)

MODEL_FILENAMES = {
    "admission_forecaster": "admission_forecaster.joblib",
    "noshow_classifier": "noshow_classifier.joblib",
    "medicine_forecaster": "medicine_forecaster.joblib",
    "doc_classifier": "doc_classifier.joblib",
}
REGISTRY_FILENAME = "model_registry.json"


def _sorted_importances(features: list[str], importances: np.ndarray) -> list[dict[str, float | str]]:
    """Format and sort feature importances in descending order."""
    total = float(np.sum(importances)) or 1.0
    items = [
        {"feature": feat, "importance": round(float(val) / total, 4)}
        for feat, val in zip(features, importances, strict=True)
    ]
    return sorted(items, key=lambda x: float(x["importance"]), reverse=True)


def _train_admission_forecaster(model_dir: Path, seed: int) -> tuple[Path, dict[str, Any]]:
    """Train GradientBoostingRegressor models for daily admissions and bed occupancy %."""
    df = generate_admission_dataset(n_days=730, seed=seed)
    features = [
        "day_of_week",
        "month",
        "season_index",
        "flu_index",
        "holiday_flag",
        "er_arrivals",
        "avg_los",
    ]
    x_data = df[features]
    y_adm = df["daily_admissions"]
    y_occ = df["bed_occupancy_pct"]

    # Chronological 80/20 split to respect time ordering
    split_idx = int(len(df) * 0.8)
    x_train, x_test = x_data.iloc[:split_idx], x_data.iloc[split_idx:]
    y_adm_train, y_adm_test = y_adm.iloc[:split_idx], y_adm.iloc[split_idx:]
    y_occ_train, y_occ_test = y_occ.iloc[:split_idx], y_occ.iloc[split_idx:]

    adm_model = GradientBoostingRegressor(
        n_estimators=160,
        max_depth=3,
        learning_rate=0.06,
        random_state=seed,
    )
    adm_model.fit(x_train, y_adm_train)
    adm_pred = adm_model.predict(x_test)

    occ_model = GradientBoostingRegressor(
        n_estimators=160,
        max_depth=3,
        learning_rate=0.06,
        random_state=seed,
    )
    occ_model.fit(x_train, y_occ_train)
    occ_pred = occ_model.predict(x_test)

    adm_mae = round(float(mean_absolute_error(y_adm_test, adm_pred)), 3)
    adm_rmse = round(float(np.sqrt(mean_squared_error(y_adm_test, adm_pred))), 3)
    adm_r2 = round(float(r2_score(y_adm_test, adm_pred)), 4)

    occ_mae = round(float(mean_absolute_error(y_occ_test, occ_pred)), 3)
    occ_rmse = round(float(np.sqrt(mean_squared_error(y_occ_test, occ_pred))), 3)
    occ_r2 = round(float(r2_score(y_occ_test, occ_pred)), 4)

    metrics = {
        "mae": adm_mae,
        "rmse": adm_rmse,
        "r2": adm_r2,
        "admissions": {"mae": adm_mae, "rmse": adm_rmse, "r2": adm_r2},
        "bed_occupancy_pct": {"mae": occ_mae, "rmse": occ_rmse, "r2": occ_r2},
    }
    feature_importances = _sorted_importances(features, adm_model.feature_importances_)
    limitations = [
        "Trained on synthetic 730-day hospital operational telemetry rather than site-specific historical EHR feeds.",
        "Does not account for sudden external mass-casualty events, ward closures, or unmodeled epidemic outbreaks.",
        "Forecast uncertainty increases beyond a 14-day horizon.",
    ]

    artifact_path = model_dir / MODEL_FILENAMES["admission_forecaster"]
    bundle = {
        "admissions_model": adm_model,
        "occupancy_model": occ_model,
        "features": features,
        "metrics": metrics,
        "feature_importances": feature_importances,
        "limitations": limitations,
    }
    joblib.dump(bundle, artifact_path)

    metadata = {
        "model_key": "admission_forecaster",
        "model_name": "Hospital Admission & Bed Occupancy Forecaster",
        "task_type": "regression",
        "algorithm": "GradientBoostingRegressor",
        "artifact_path": str(artifact_path),
        "dataset_rows": int(len(df)),
        "features": features,
        "metrics": metrics,
        "feature_importances": feature_importances,
        "limitations": limitations,
    }
    return artifact_path, metadata


def _train_noshow_classifier(model_dir: Path, seed: int) -> tuple[Path, dict[str, Any]]:
    """Train RandomForestClassifier for appointment no-show risk prediction."""
    df = generate_noshow_dataset(n_rows=3000, seed=seed)
    features = [
        "lead_time_days",
        "age",
        "previous_noshows",
        "previous_visits",
        "distance_km",
        "sms_reminder_sent",
        "is_monday",
        "morning_slot",
        "rain_indicator",
        "insurance_active",
    ]
    x_data = df[features]
    y_data = df["no_show"]

    x_train, x_test, y_train, y_test = train_test_split(
        x_data, y_data, test_size=0.2, random_state=seed, stratify=y_data
    )

    clf = RandomForestClassifier(
        n_estimators=180,
        max_depth=9,
        min_samples_leaf=4,
        class_weight="balanced_subsample",
        random_state=seed,
        n_jobs=1,
    )
    clf.fit(x_train, y_train)
    y_pred = clf.predict(x_test)
    y_prob = clf.predict_proba(x_test)[:, 1]

    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
    }
    feature_importances = _sorted_importances(features, clf.feature_importances_)
    limitations = [
        "Trained on synthetic outpatient scheduling records; calibration should be validated against local clinic populations.",
        "Does not incorporate clinical diagnosis severity, socioeconomic barriers, or real-time transit disruptions.",
        "Designed strictly to prioritize outreach reminders, never to deny or penalize patient care.",
    ]

    artifact_path = model_dir / MODEL_FILENAMES["noshow_classifier"]
    bundle = {
        "model": clf,
        "features": features,
        "metrics": metrics,
        "feature_importances": feature_importances,
        "limitations": limitations,
    }
    joblib.dump(bundle, artifact_path)

    metadata = {
        "model_key": "noshow_classifier",
        "model_name": "Appointment No-Show Risk Classifier",
        "task_type": "binary_classification",
        "algorithm": "RandomForestClassifier",
        "artifact_path": str(artifact_path),
        "dataset_rows": int(len(df)),
        "features": features,
        "metrics": metrics,
        "feature_importances": feature_importances,
        "limitations": limitations,
    }
    return artifact_path, metadata


def _train_medicine_forecaster(model_dir: Path, seed: int) -> tuple[Path, dict[str, Any]]:
    """Train RandomForestRegressor pipeline for daily medicine unit consumption."""
    df = generate_medicine_demand_dataset(n_rows=1800, seed=seed)
    categorical_features = ["medicine_category"]
    numeric_features = [
        "daily_opd_volume",
        "active_ipd_count",
        "seasonal_respiratory_index",
        "prev_7d_avg_dispensed",
        "prev_30d_avg_dispensed",
        "day_of_week",
    ]
    features = categorical_features + numeric_features

    x_data = df[features]
    y_data = df["units_consumed"]

    x_train, x_test, y_train, y_test = train_test_split(
        x_data, y_data, test_size=0.2, random_state=seed
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_features),
            ("num", "passthrough", numeric_features),
        ]
    )
    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "regressor",
                RandomForestRegressor(
                    n_estimators=160,
                    max_depth=12,
                    min_samples_leaf=2,
                    random_state=seed,
                    n_jobs=1,
                ),
            ),
        ]
    )
    pipeline.fit(x_train, y_train)
    y_pred = pipeline.predict(x_test)

    metrics = {
        "mae": round(float(mean_absolute_error(y_test, y_pred)), 3),
        "rmse": round(float(np.sqrt(mean_squared_error(y_test, y_pred))), 3),
        "r2": round(float(r2_score(y_test, y_pred)), 4),
    }

    # Aggregate one-hot category importances back to the 7 input features
    ohe: OneHotEncoder = pipeline.named_steps["preprocessor"].named_transformers_["cat"]
    n_cat_cols = len(ohe.get_feature_names_out(categorical_features))
    raw_imp = pipeline.named_steps["regressor"].feature_importances_
    agg_imp = np.array(
        [float(np.sum(raw_imp[:n_cat_cols]))] + [float(v) for v in raw_imp[n_cat_cols:]]
    )
    feature_importances = _sorted_importances(features, agg_imp)
    limitations = [
        "Trained on synthetic category-level pharmacy dispensing patterns rather than SKU-specific supplier lead times.",
        "Assumes stable formulary protocols and does not model sudden drug recalls or formulary substitutions.",
        "Reorder quantities are planning estimates requiring pharmacist and procurement verification.",
    ]

    artifact_path = model_dir / MODEL_FILENAMES["medicine_forecaster"]
    bundle = {
        "model": pipeline,
        "features": features,
        "metrics": metrics,
        "feature_importances": feature_importances,
        "limitations": limitations,
    }
    joblib.dump(bundle, artifact_path)

    metadata = {
        "model_key": "medicine_forecaster",
        "model_name": "Pharmacy Medicine Demand Forecaster",
        "task_type": "regression",
        "algorithm": "RandomForestRegressor",
        "artifact_path": str(artifact_path),
        "dataset_rows": int(len(df)),
        "features": features,
        "metrics": metrics,
        "feature_importances": feature_importances,
        "limitations": limitations,
    }
    return artifact_path, metadata


def _train_doc_classifier(model_dir: Path, seed: int) -> tuple[Path, dict[str, Any]]:
    """Train TF-IDF + LogisticRegression classifier for medical document categorization."""
    df = generate_medical_document_corpus(seed=seed)
    x_data = df["text"]
    y_data = df["document_type"]

    x_train, x_test, y_train, y_test = train_test_split(
        x_data, y_data, test_size=0.2, random_state=seed, stratify=y_data
    )

    pipeline = Pipeline(
        steps=[
            (
                "tfidf",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    max_features=5000,
                    stop_words="english",
                    sublinear_tf=True,
                ),
            ),
            (
                "clf",
                LogisticRegression(
                    max_iter=1000,
                    C=2.0,
                    random_state=seed,
                ),
            ),
        ]
    )
    pipeline.fit(x_train, y_train)
    y_pred = pipeline.predict(x_test)

    classes = [str(c) for c in pipeline.named_steps["clf"].classes_]
    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "f1_macro": round(float(f1_score(y_test, y_pred, average="macro")), 4),
        "classes": classes,
    }

    # Summarize top discriminative TF-IDF terms across classes
    vectorizer: TfidfVectorizer = pipeline.named_steps["tfidf"]
    clf: LogisticRegression = pipeline.named_steps["clf"]
    vocab = np.array(vectorizer.get_feature_names_out())
    coef_magnitude = np.mean(np.abs(clf.coef_), axis=0)
    top_indices = np.argsort(coef_magnitude)[::-1][:10]
    top_terms = vocab[top_indices].tolist()
    top_scores = coef_magnitude[top_indices]
    feature_importances = _sorted_importances(top_terms, top_scores)

    limitations = [
        "Trained on 350 synthetic structured document templates across 5 clinical/administrative categories.",
        "Classification quality depends on legible OCR text; severely degraded scans without Tesseract may yield low confidence.",
        "Regex entity extraction covers standard English clinical headings and may miss non-standard layouts.",
    ]

    artifact_path = model_dir / MODEL_FILENAMES["doc_classifier"]
    bundle = {
        "model": pipeline,
        "classes": classes,
        "metrics": metrics,
        "feature_importances": feature_importances,
        "limitations": limitations,
    }
    joblib.dump(bundle, artifact_path)

    metadata = {
        "model_key": "doc_classifier",
        "model_name": "Medical Document OCR Classifier",
        "task_type": "multiclass_text_classification",
        "algorithm": "TfidfVectorizer + LogisticRegression",
        "artifact_path": str(artifact_path),
        "dataset_rows": int(len(df)),
        "features": ["tfidf_unigrams_bigrams"],
        "metrics": metrics,
        "feature_importances": feature_importances,
        "limitations": limitations,
    }
    return artifact_path, metadata


def train_all_models(model_dir: Path | None = None, seed: int | None = None) -> dict[str, Any]:
    """Train all 4 local Scikit-learn models and persist model_registry.json."""
    settings = get_settings()
    target_dir = Path(model_dir) if model_dir is not None else settings.MODEL_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    effective_seed = settings.RANDOM_SEED if seed is None else seed
    trained_at = datetime.now(UTC).isoformat()

    models_meta: dict[str, Any] = {}
    for trainer in (
        _train_admission_forecaster,
        _train_noshow_classifier,
        _train_medicine_forecaster,
        _train_doc_classifier,
    ):
        _, meta = trainer(target_dir, effective_seed)
        meta["trained_at"] = trained_at
        models_meta[meta["model_key"]] = meta

    registry = {
        "trained_at": trained_at,
        "seed": effective_seed,
        "models": models_meta,
    }
    registry_path = target_dir / REGISTRY_FILENAME
    registry_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    return registry


def models_exist(model_dir: Path | None = None) -> bool:
    """Return True if all 4 .joblib artifacts and model_registry.json exist."""
    target_dir = Path(model_dir) if model_dir is not None else get_settings().MODEL_DIR
    required = [target_dir / fname for fname in MODEL_FILENAMES.values()] + [
        target_dir / REGISTRY_FILENAME
    ]
    return all(path.exists() for path in required)


def ensure_models_trained(model_dir: Path | None = None, seed: int | None = None) -> dict[str, Any]:
    """Train models if artifacts are missing; otherwise load and return the registry."""
    target_dir = Path(model_dir) if model_dir is not None else get_settings().MODEL_DIR
    if not models_exist(target_dir):
        return train_all_models(model_dir=target_dir, seed=seed)
    return load_registry(model_dir=target_dir)


def load_registry(model_dir: Path | None = None) -> dict[str, Any]:
    """Load model_registry.json, auto-training first if missing."""
    target_dir = Path(model_dir) if model_dir is not None else get_settings().MODEL_DIR
    registry_path = target_dir / REGISTRY_FILENAME
    if not registry_path.exists():
        return train_all_models(model_dir=target_dir)
    return json.loads(registry_path.read_text(encoding="utf-8"))


def load_model_bundle(model_key: str, model_dir: Path | None = None) -> dict[str, Any]:
    """Load a persisted Joblib model bundle by key, auto-training if absent."""
    if model_key not in MODEL_FILENAMES:
        raise KeyError(f"Unknown model key: {model_key}")
    target_dir = Path(model_dir) if model_dir is not None else get_settings().MODEL_DIR
    if not models_exist(target_dir):
        train_all_models(model_dir=target_dir)
    artifact_path = target_dir / MODEL_FILENAMES[model_key]
    return joblib.load(artifact_path)


if __name__ == "__main__":
    result = train_all_models()
    print(f"Trained {len(result['models'])} models at {result['trained_at']}")

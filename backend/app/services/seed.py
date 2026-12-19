"""Seed the SQLite database with realistic registry, experiment, and drift records."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.orm import Experiment, ExperimentRun, ModelVersion, RegisteredModel
from app.services.drift import persist_batch
from app.services.drift_engine import generate_baseline_sample, generate_current_sample


def _ts(days_ago: int, hours: int = 0) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days_ago, hours=hours)


def _add_run(
    db: Session,
    experiment: Experiment,
    run_name: str,
    hyperparameters: dict,
    accuracy: float,
    f1_score: float,
    roc_auc: float,
    p95_latency_ms: float,
    duration_seconds: int,
    days_ago: int,
) -> None:
    started = _ts(days_ago, hours=3)
    db.add(
        ExperimentRun(
            experiment_id=experiment.id,
            run_name=run_name,
            status="completed",
            hyperparameters_json=json.dumps(hyperparameters),
            accuracy=accuracy,
            f1_score=f1_score,
            roc_auc=roc_auc,
            p95_latency_ms=p95_latency_ms,
            duration_seconds=duration_seconds,
            started_at=started,
            ended_at=started + timedelta(seconds=duration_seconds),
        )
    )


def seed_if_empty(db: Session) -> bool:
    """Populate the database once. Returns True when seed data was written."""
    if db.query(RegisteredModel).count() > 0:
        return False

    fraud = RegisteredModel(
        name="fraud-detector",
        description="Real-time card-not-present fraud classifier scoring checkout events.",
        task_type="binary_classification",
        framework="xgboost",
        owner="Risk Platform",
        created_at=_ts(120),
    )
    churn = RegisteredModel(
        name="churn-predictor",
        description="Subscription churn model used by retention campaigns.",
        task_type="binary_classification",
        framework="lightgbm",
        owner="Growth Science",
        created_at=_ts(96),
    )
    credit = RegisteredModel(
        name="credit-risk-scorer",
        description="Application credit risk score for underwriting decisions.",
        task_type="binary_classification",
        framework="scikit-learn",
        owner="Credit Decisioning",
        created_at=_ts(80),
    )
    db.add_all([fraud, churn, credit])
    db.flush()

    fraud_versions = [
        ModelVersion(
            model_id=fraud.id,
            version=1,
            stage="Archived",
            artifact_uri="s3://pulseml-artifacts/fraud-detector/v1/model.json",
            description="Baseline gradient boosted trees with raw amount features.",
            accuracy=0.941,
            f1_score=0.812,
            roc_auc=0.933,
            p95_latency_ms=18.4,
            training_rows=420_000,
            created_at=_ts(110),
            promoted_at=_ts(108),
        ),
        ModelVersion(
            model_id=fraud.id,
            version=2,
            stage="Archived",
            artifact_uri="s3://pulseml-artifacts/fraud-detector/v2/model.json",
            description="Added device trust and velocity windows.",
            accuracy=0.953,
            f1_score=0.846,
            roc_auc=0.951,
            p95_latency_ms=16.9,
            training_rows=510_000,
            created_at=_ts(74),
            promoted_at=_ts(70),
        ),
        ModelVersion(
            model_id=fraud.id,
            version=3,
            stage="Staging",
            artifact_uri="s3://pulseml-artifacts/fraud-detector/v3/model.json",
            description="Calibrated probabilities with merchant graph embeddings.",
            accuracy=0.961,
            f1_score=0.871,
            roc_auc=0.964,
            p95_latency_ms=21.2,
            training_rows=640_000,
            created_at=_ts(12),
            promoted_at=_ts(11),
        ),
        ModelVersion(
            model_id=fraud.id,
            version=4,
            stage="Production",
            artifact_uri="s3://pulseml-artifacts/fraud-detector/v4/model.json",
            description="Production candidate with monotonic amount constraints.",
            accuracy=0.958,
            f1_score=0.864,
            roc_auc=0.959,
            p95_latency_ms=14.7,
            training_rows=640_000,
            created_at=_ts(28),
            promoted_at=_ts(21),
        ),
    ]
    churn_versions = [
        ModelVersion(
            model_id=churn.id,
            version=1,
            stage="Archived",
            artifact_uri="s3://pulseml-artifacts/churn-predictor/v1/model.txt",
            description="Logistic baseline on tenure and usage features.",
            accuracy=0.812,
            f1_score=0.704,
            roc_auc=0.841,
            p95_latency_ms=9.1,
            training_rows=180_000,
            created_at=_ts(90),
            promoted_at=_ts(88),
        ),
        ModelVersion(
            model_id=churn.id,
            version=2,
            stage="Production",
            artifact_uri="s3://pulseml-artifacts/churn-predictor/v2/model.txt",
            description="LightGBM with engagement recency and support-ticket counts.",
            accuracy=0.847,
            f1_score=0.761,
            roc_auc=0.889,
            p95_latency_ms=11.6,
            training_rows=240_000,
            created_at=_ts(40),
            promoted_at=_ts(33),
        ),
        ModelVersion(
            model_id=churn.id,
            version=3,
            stage="Staging",
            artifact_uri="s3://pulseml-artifacts/churn-predictor/v3/model.txt",
            description="Adds cohort embeddings and price-sensitivity features.",
            accuracy=0.859,
            f1_score=0.778,
            roc_auc=0.901,
            p95_latency_ms=13.4,
            training_rows=265_000,
            created_at=_ts(6),
            promoted_at=_ts(5),
        ),
    ]
    credit_versions = [
        ModelVersion(
            model_id=credit.id,
            version=1,
            stage="Production",
            artifact_uri="s3://pulseml-artifacts/credit-risk-scorer/v1/model.joblib",
            description="Random forest scorecard with monotonic bureau constraints.",
            accuracy=0.884,
            f1_score=0.802,
            roc_auc=0.917,
            p95_latency_ms=22.8,
            training_rows=310_000,
            created_at=_ts(60),
            promoted_at=_ts(52),
        ),
        ModelVersion(
            model_id=credit.id,
            version=2,
            stage="Staging",
            artifact_uri="s3://pulseml-artifacts/credit-risk-scorer/v2/model.joblib",
            description="Gradient boosting challenger with cash-flow features.",
            accuracy=0.896,
            f1_score=0.821,
            roc_auc=0.931,
            p95_latency_ms=19.5,
            training_rows=348_000,
            created_at=_ts(9),
            promoted_at=_ts(8),
        ),
    ]
    db.add_all(fraud_versions + churn_versions + credit_versions)
    db.flush()

    fraud_exp = Experiment(
        model_id=fraud.id,
        name="fraud-detector-hpo",
        description="Hyperparameter search over tree depth, learning rate, and subsample.",
        created_at=_ts(35),
    )
    churn_exp = Experiment(
        model_id=churn.id,
        name="churn-feature-ablation",
        description="Ablation of engagement, billing, and support features.",
        created_at=_ts(22),
    )
    credit_exp = Experiment(
        model_id=credit.id,
        name="credit-risk-calibration",
        description="Calibration and regularization sweep for the underwriting score.",
        created_at=_ts(16),
    )
    db.add_all([fraud_exp, churn_exp, credit_exp])
    db.flush()

    fraud_runs = [
        ("hpo-depth4-lr010", {"max_depth": 4, "learning_rate": 0.10, "n_estimators": 240, "subsample": 0.8, "colsample_bytree": 0.8}, 0.946, 0.831, 0.944, 13.2, 410, 34),
        ("hpo-depth6-lr008", {"max_depth": 6, "learning_rate": 0.08, "n_estimators": 320, "subsample": 0.85, "colsample_bytree": 0.75}, 0.953, 0.849, 0.953, 14.1, 520, 33),
        ("hpo-depth6-lr005", {"max_depth": 6, "learning_rate": 0.05, "n_estimators": 420, "subsample": 0.9, "colsample_bytree": 0.8}, 0.957, 0.858, 0.958, 14.6, 640, 32),
        ("hpo-depth8-lr005", {"max_depth": 8, "learning_rate": 0.05, "n_estimators": 380, "subsample": 0.8, "colsample_bytree": 0.7}, 0.959, 0.866, 0.961, 16.8, 710, 31),
        ("hpo-depth5-lr006", {"max_depth": 5, "learning_rate": 0.06, "n_estimators": 360, "subsample": 0.88, "colsample_bytree": 0.82}, 0.958, 0.864, 0.959, 14.7, 580, 29),
        ("hpo-depth7-lr004", {"max_depth": 7, "learning_rate": 0.04, "n_estimators": 500, "subsample": 0.86, "colsample_bytree": 0.78}, 0.961, 0.871, 0.964, 21.2, 860, 13),
    ]
    for payload in fraud_runs:
        _add_run(db, fraud_exp, *payload)

    churn_runs = [
        ("ablation-core", {"num_leaves": 31, "learning_rate": 0.05, "n_estimators": 280, "feature_set": "core"}, 0.821, 0.718, 0.852, 9.8, 240, 21),
        ("ablation-engagement", {"num_leaves": 47, "learning_rate": 0.05, "n_estimators": 320, "feature_set": "engagement"}, 0.838, 0.744, 0.873, 10.7, 290, 20),
        ("ablation-billing", {"num_leaves": 47, "learning_rate": 0.04, "n_estimators": 360, "feature_set": "billing"}, 0.844, 0.753, 0.881, 11.1, 330, 19),
        ("ablation-support", {"num_leaves": 63, "learning_rate": 0.04, "n_estimators": 400, "feature_set": "support"}, 0.847, 0.761, 0.889, 11.6, 360, 18),
        ("ablation-full", {"num_leaves": 63, "learning_rate": 0.03, "n_estimators": 480, "feature_set": "full"}, 0.859, 0.778, 0.901, 13.4, 440, 7),
    ]
    for payload in churn_runs:
        _add_run(db, churn_exp, *payload)

    credit_runs = [
        ("rf-depth8", {"n_estimators": 200, "max_depth": 8, "min_samples_leaf": 20, "class_weight": "balanced"}, 0.871, 0.784, 0.902, 18.4, 190, 15),
        ("rf-depth12", {"n_estimators": 280, "max_depth": 12, "min_samples_leaf": 12, "class_weight": "balanced"}, 0.884, 0.802, 0.917, 22.8, 260, 14),
        ("gb-lr008", {"n_estimators": 240, "learning_rate": 0.08, "max_depth": 3, "subsample": 0.9}, 0.889, 0.811, 0.923, 17.6, 310, 12),
        ("gb-lr005", {"n_estimators": 360, "learning_rate": 0.05, "max_depth": 3, "subsample": 0.85}, 0.896, 0.821, 0.931, 19.5, 390, 10),
        ("gb-lr003-calibrated", {"n_estimators": 480, "learning_rate": 0.03, "max_depth": 4, "subsample": 0.8}, 0.898, 0.826, 0.934, 23.1, 470, 8),
    ]
    for payload in credit_runs:
        _add_run(db, credit_exp, *payload)

    db.commit()

    production = next(version for version in fraud_versions if version.stage == "Production")
    baseline = generate_baseline_sample(sample_size=4000, seed=42)
    history = [
        ("monitor-2026-12-12", "mild", 11, 1800),
        ("monitor-2026-12-13", "mild", 17, 1900),
        ("monitor-2026-12-14", "mild", 23, 2000),
        ("monitor-2026-12-15", "moderate", 31, 2100),
        ("monitor-2026-12-16", "mild", 41, 2000),
        ("monitor-2026-12-17", "moderate", 53, 2200),
        ("monitor-2026-12-18", "moderate", 67, 2300),
    ]
    for label, intensity, seed, sample_size in history:
        current = generate_current_sample(sample_size=sample_size, intensity=intensity, seed=seed)
        persist_batch(
            db=db,
            model_version=production,
            batch_label=label,
            sample_size=sample_size,
            baseline=baseline,
            current=current,
        )

    return True

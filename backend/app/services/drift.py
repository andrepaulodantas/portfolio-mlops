"""Persistence and simulation workflow for drift monitoring."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session, selectinload

from app.models.orm import DriftBatch, DriftMetric, ModelVersion, RegisteredModel
from app.models.schemas import DriftBatchOut, DriftHistoryPoint, DriftMetricOut
from app.services.drift_engine import (
    FEATURE_KINDS,
    evaluate_batch,
    generate_baseline_sample,
    generate_current_sample,
)
from app.services.registry import get_production_version


class DriftError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def persist_batch(
    db: Session,
    model_version: ModelVersion,
    batch_label: str,
    sample_size: int,
    baseline: dict,
    current: dict,
) -> DriftBatch:
    result = evaluate_batch(baseline, current, feature_kinds=FEATURE_KINDS)
    batch = DriftBatch(
        model_version_id=model_version.id,
        batch_label=batch_label,
        sample_size=sample_size,
        overall_status=result.overall_status,
        max_psi=result.max_psi,
        max_ks=result.max_ks,
        drifted_feature_count=result.drifted_feature_count,
        created_at=_utcnow(),
    )
    db.add(batch)
    db.flush()
    for feature in result.features:
        db.add(
            DriftMetric(
                batch_id=batch.id,
                feature_name=feature.feature_name,
                feature_kind=feature.feature_kind,
                psi=feature.psi,
                ks_statistic=feature.ks_statistic,
                ks_pvalue=feature.ks_pvalue,
                status=feature.status,
                baseline_mean=feature.baseline_mean,
                current_mean=feature.current_mean,
                baseline_std=feature.baseline_std,
                current_std=feature.current_std,
            )
        )
    db.commit()
    db.refresh(batch)
    return batch


def _serialize_batch(batch: DriftBatch) -> DriftBatchOut:
    version = batch.model_version
    model = version.model
    return DriftBatchOut(
        id=batch.id,
        model_version_id=version.id,
        model_name=model.name,
        model_version=version.version,
        batch_label=batch.batch_label,
        sample_size=batch.sample_size,
        overall_status=batch.overall_status,
        max_psi=batch.max_psi,
        max_ks=batch.max_ks,
        drifted_feature_count=batch.drifted_feature_count,
        created_at=batch.created_at,
        metrics=[DriftMetricOut.model_validate(metric) for metric in batch.metrics],
    )


def _load_batch(db: Session, batch_id: int) -> DriftBatch:
    batch = (
        db.query(DriftBatch)
        .options(
            selectinload(DriftBatch.metrics),
            selectinload(DriftBatch.model_version).selectinload(ModelVersion.model),
        )
        .filter(DriftBatch.id == batch_id)
        .one_or_none()
    )
    if batch is None:
        raise DriftError("Drift batch was not found.", status_code=404)
    return batch


def latest_batch(db: Session, model_name: str | None = None) -> DriftBatchOut | None:
    query = (
        db.query(DriftBatch)
        .join(ModelVersion)
        .join(RegisteredModel)
        .options(
            selectinload(DriftBatch.metrics),
            selectinload(DriftBatch.model_version).selectinload(ModelVersion.model),
        )
        .order_by(DriftBatch.created_at.desc())
    )
    if model_name:
        query = query.filter(RegisteredModel.name == model_name)
    batch = query.first()
    if batch is None:
        return None
    return _serialize_batch(batch)


def list_history(db: Session, limit: int = 24) -> list[DriftHistoryPoint]:
    batches = (
        db.query(DriftBatch)
        .order_by(DriftBatch.created_at.asc())
        .all()
    )
    selected = batches[-limit:]
    return [
        DriftHistoryPoint(
            batch_id=batch.id,
            batch_label=batch.batch_label,
            created_at=batch.created_at,
            max_psi=batch.max_psi,
            max_ks=batch.max_ks,
            overall_status=batch.overall_status,
            drifted_feature_count=batch.drifted_feature_count,
        )
        for batch in selected
    ]


def resolve_production_version(db: Session) -> ModelVersion:
    production = (
        db.query(ModelVersion)
        .join(RegisteredModel)
        .options(selectinload(ModelVersion.model))
        .filter(RegisteredModel.name == "fraud-detector", ModelVersion.stage == "Production")
        .one_or_none()
    )
    if production is None:
        production = get_production_version(db)
    if production is None:
        raise DriftError("No Production model is available for drift simulation.")
    return production


def simulate_production_drift(
    db: Session,
    intensity: str = "moderate",
    sample_size: int = 2500,
    seed: int | None = None,
    baseline: dict | None = None,
    current: dict | None = None,
) -> DriftBatchOut:
    """Score a synthetic live batch against the fraud-detector Production model."""
    production = resolve_production_version(db)
    baseline_sample = baseline or generate_baseline_sample(sample_size=4000, seed=42)
    current_sample = current or generate_current_sample(
        sample_size=sample_size, intensity=intensity, seed=seed
    )
    label = f"live-{intensity}-{_utcnow().strftime('%Y%m%d-%H%M%S')}"
    batch = persist_batch(
        db=db,
        model_version=production,
        batch_label=label,
        sample_size=sample_size,
        baseline=baseline_sample,
        current=current_sample,
    )
    return _serialize_batch(_load_batch(db, batch.id))


def count_open_alerts(db: Session) -> int:
    latest = latest_batch(db)
    if latest is None:
        return 0
    return latest.drifted_feature_count

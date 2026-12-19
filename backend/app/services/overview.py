"""Dashboard summary aggregations."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.orm import Experiment, ExperimentRun, ModelVersion, RegisteredModel
from app.models.schemas import OverviewOut
from app.services.drift import count_open_alerts, latest_batch
from app.services.registry import get_production_version


def build_overview(db: Session) -> OverviewOut:
    registered_models = db.query(func.count(RegisteredModel.id)).scalar() or 0
    production_models = (
        db.query(func.count(ModelVersion.id)).filter(ModelVersion.stage == "Production").scalar() or 0
    )
    staging_versions = (
        db.query(func.count(ModelVersion.id)).filter(ModelVersion.stage == "Staging").scalar() or 0
    )
    archived_versions = (
        db.query(func.count(ModelVersion.id)).filter(ModelVersion.stage == "Archived").scalar() or 0
    )
    experiment_count = db.query(func.count(Experiment.id)).scalar() or 0
    run_count = db.query(func.count(ExperimentRun.id)).scalar() or 0
    latest = latest_batch(db)
    production = get_production_version(db)

    fraud_production = (
        db.query(ModelVersion)
        .join(RegisteredModel)
        .filter(RegisteredModel.name == "fraud-detector", ModelVersion.stage == "Production")
        .one_or_none()
    )
    serving = fraud_production or production

    return OverviewOut(
        registered_models=registered_models,
        production_models=production_models,
        staging_versions=staging_versions,
        archived_versions=archived_versions,
        experiment_count=experiment_count,
        run_count=run_count,
        latest_drift_status=latest.overall_status if latest else None,
        latest_max_psi=latest.max_psi if latest else None,
        latest_max_ks=latest.max_ks if latest else None,
        open_drift_alerts=count_open_alerts(db),
        production_accuracy=serving.accuracy if serving else None,
        production_roc_auc=serving.roc_auc if serving else None,
        production_p95_latency_ms=serving.p95_latency_ms if serving else None,
    )

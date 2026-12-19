"""Experiment tracking queries and run comparison."""

import json

from sqlalchemy.orm import Session, selectinload

from app.models.orm import Experiment, ExperimentRun
from app.models.schemas import CompareRunsOut, ExperimentOut, ExperimentRunOut


class ExperimentError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _serialize_run(run: ExperimentRun) -> ExperimentRunOut:
    return ExperimentRunOut(
        id=run.id,
        experiment_id=run.experiment_id,
        run_name=run.run_name,
        status=run.status,
        hyperparameters=json.loads(run.hyperparameters_json),
        accuracy=run.accuracy,
        f1_score=run.f1_score,
        roc_auc=run.roc_auc,
        p95_latency_ms=run.p95_latency_ms,
        duration_seconds=run.duration_seconds,
        started_at=run.started_at,
        ended_at=run.ended_at,
    )


def _serialize_experiment(experiment: Experiment, include_runs: bool = True) -> ExperimentOut:
    runs = [_serialize_run(run) for run in experiment.runs] if include_runs else []
    best = max((run.roc_auc for run in experiment.runs), default=None)
    return ExperimentOut(
        id=experiment.id,
        model_id=experiment.model_id,
        model_name=experiment.model.name,
        name=experiment.name,
        description=experiment.description,
        created_at=experiment.created_at,
        run_count=len(experiment.runs),
        best_roc_auc=best,
        runs=runs,
    )


def list_experiments(db: Session) -> list[ExperimentOut]:
    experiments = (
        db.query(Experiment)
        .options(selectinload(Experiment.runs), selectinload(Experiment.model))
        .order_by(Experiment.created_at.desc())
        .all()
    )
    return [_serialize_experiment(experiment) for experiment in experiments]


def get_experiment(db: Session, experiment_id: int) -> ExperimentOut:
    experiment = (
        db.query(Experiment)
        .options(selectinload(Experiment.runs), selectinload(Experiment.model))
        .filter(Experiment.id == experiment_id)
        .one_or_none()
    )
    if experiment is None:
        raise ExperimentError("Experiment was not found.", status_code=404)
    return _serialize_experiment(experiment)


def get_run(db: Session, run_id: int) -> ExperimentRunOut:
    run = db.query(ExperimentRun).filter(ExperimentRun.id == run_id).one_or_none()
    if run is None:
        raise ExperimentError("Experiment run was not found.", status_code=404)
    return _serialize_run(run)


def compare_runs(db: Session, run_ids: list[int]) -> CompareRunsOut:
    unique_ids = list(dict.fromkeys(run_ids))
    if len(unique_ids) < 2:
        raise ExperimentError("Select at least two distinct runs to compare.")

    runs = db.query(ExperimentRun).filter(ExperimentRun.id.in_(unique_ids)).all()
    found = {run.id: run for run in runs}
    missing = [run_id for run_id in unique_ids if run_id not in found]
    if missing:
        raise ExperimentError(f"Unknown run identifiers: {missing}", status_code=404)

    ordered = [_serialize_run(found[run_id]) for run_id in unique_ids]
    hyperparameter_keys = sorted({key for run in ordered for key in run.hyperparameters})
    metric_series = {
        "accuracy": [run.accuracy for run in ordered],
        "f1_score": [run.f1_score for run in ordered],
        "roc_auc": [run.roc_auc for run in ordered],
        "p95_latency_ms": [run.p95_latency_ms for run in ordered],
    }
    return CompareRunsOut(runs=ordered, metric_series=metric_series, hyperparameter_keys=hyperparameter_keys)

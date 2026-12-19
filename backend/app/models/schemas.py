"""Pydantic request and response schemas."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


StageName = Literal["Staging", "Production", "Archived"]
DriftStatus = Literal["stable", "warning", "critical"]


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str


class ModelVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    model_id: int
    version: int
    stage: str
    artifact_uri: str
    description: str
    accuracy: float
    f1_score: float
    roc_auc: float
    p95_latency_ms: float
    training_rows: int
    created_at: datetime
    promoted_at: datetime | None


class RegisteredModelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    task_type: str
    framework: str
    owner: str
    created_at: datetime
    versions: list[ModelVersionOut] = Field(default_factory=list)
    production_version: int | None = None
    staging_version: int | None = None


class PromoteRequest(BaseModel):
    target_stage: StageName


class StageTransitionOut(BaseModel):
    model_id: int
    model_name: str
    version_id: int
    version: int
    previous_stage: str
    current_stage: str
    archived_version_ids: list[int] = Field(default_factory=list)
    message: str


class ExperimentRunOut(BaseModel):
    id: int
    experiment_id: int
    run_name: str
    status: str
    hyperparameters: dict[str, Any]
    accuracy: float
    f1_score: float
    roc_auc: float
    p95_latency_ms: float
    duration_seconds: int
    started_at: datetime
    ended_at: datetime


class ExperimentOut(BaseModel):
    id: int
    model_id: int
    model_name: str
    name: str
    description: str
    created_at: datetime
    run_count: int
    best_roc_auc: float | None = None
    runs: list[ExperimentRunOut] = Field(default_factory=list)


class CompareRunsRequest(BaseModel):
    run_ids: list[int] = Field(min_length=2, max_length=8)


class CompareRunsOut(BaseModel):
    runs: list[ExperimentRunOut]
    metric_series: dict[str, list[float]]
    hyperparameter_keys: list[str]


class DriftMetricOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    feature_name: str
    feature_kind: str
    psi: float
    ks_statistic: float
    ks_pvalue: float
    status: str
    baseline_mean: float
    current_mean: float
    baseline_std: float
    current_std: float


class DriftBatchOut(BaseModel):
    id: int
    model_version_id: int
    model_name: str
    model_version: int
    batch_label: str
    sample_size: int
    overall_status: str
    max_psi: float
    max_ks: float
    drifted_feature_count: int
    created_at: datetime
    metrics: list[DriftMetricOut] = Field(default_factory=list)


class DriftSimulateRequest(BaseModel):
    intensity: Literal["mild", "moderate", "severe"] = "moderate"
    sample_size: int = Field(default=2500, ge=500, le=20000)


class DriftHistoryPoint(BaseModel):
    batch_id: int
    batch_label: str
    created_at: datetime
    max_psi: float
    max_ks: float
    overall_status: str
    drifted_feature_count: int


class OverviewOut(BaseModel):
    registered_models: int
    production_models: int
    staging_versions: int
    archived_versions: int
    experiment_count: int
    run_count: int
    latest_drift_status: str | None
    latest_max_psi: float | None
    latest_max_ks: float | None
    open_drift_alerts: int
    production_accuracy: float | None
    production_roc_auc: float | None
    production_p95_latency_ms: float | None

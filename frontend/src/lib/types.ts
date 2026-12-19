export type StageName = "Staging" | "Production" | "Archived";
export type DriftStatus = "stable" | "warning" | "critical";
export type DriftIntensity = "mild" | "moderate" | "severe";

export interface ModelVersion {
  id: number;
  model_id: number;
  version: number;
  stage: StageName;
  artifact_uri: string;
  description: string;
  accuracy: number;
  f1_score: number;
  roc_auc: number;
  p95_latency_ms: number;
  training_rows: number;
  created_at: string;
  promoted_at: string | null;
}

export interface RegisteredModel {
  id: number;
  name: string;
  description: string;
  task_type: string;
  framework: string;
  owner: string;
  created_at: string;
  versions: ModelVersion[];
  production_version: number | null;
  staging_version: number | null;
}

export interface StageTransition {
  model_id: number;
  model_name: string;
  version_id: number;
  version: number;
  previous_stage: string;
  current_stage: string;
  archived_version_ids: number[];
  message: string;
}

export interface ExperimentRun {
  id: number;
  experiment_id: number;
  run_name: string;
  status: string;
  hyperparameters: Record<string, string | number>;
  accuracy: number;
  f1_score: number;
  roc_auc: number;
  p95_latency_ms: number;
  duration_seconds: number;
  started_at: string;
  ended_at: string;
}

export interface Experiment {
  id: number;
  model_id: number;
  model_name: string;
  name: string;
  description: string;
  created_at: string;
  run_count: number;
  best_roc_auc: number | null;
  runs: ExperimentRun[];
}

export interface CompareRuns {
  runs: ExperimentRun[];
  metric_series: Record<string, number[]>;
  hyperparameter_keys: string[];
}

export interface DriftMetric {
  id?: number;
  feature_name: string;
  feature_kind: string;
  psi: number;
  ks_statistic: number;
  ks_pvalue: number;
  status: DriftStatus;
  baseline_mean: number;
  current_mean: number;
  baseline_std: number;
  current_std: number;
}

export interface DriftBatch {
  id: number;
  model_version_id: number;
  model_name: string;
  model_version: number;
  batch_label: string;
  sample_size: number;
  overall_status: DriftStatus;
  max_psi: number;
  max_ks: number;
  drifted_feature_count: number;
  created_at: string;
  metrics: DriftMetric[];
}

export interface DriftHistoryPoint {
  batch_id: number;
  batch_label: string;
  created_at: string;
  max_psi: number;
  max_ks: number;
  overall_status: DriftStatus;
  drifted_feature_count: number;
}

export interface Overview {
  registered_models: number;
  production_models: number;
  staging_versions: number;
  archived_versions: number;
  experiment_count: number;
  run_count: number;
  latest_drift_status: DriftStatus | null;
  latest_max_psi: number | null;
  latest_max_ks: number | null;
  open_drift_alerts: number;
  production_accuracy: number | null;
  production_roc_auc: number | null;
  production_p95_latency_ms: number | null;
}

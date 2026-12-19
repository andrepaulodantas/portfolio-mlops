import type {
  CompareRuns,
  DriftBatch,
  DriftHistoryPoint,
  DriftIntensity,
  Experiment,
  Overview,
  RegisteredModel,
  StageName,
  StageTransition,
} from "./types";

const API_BASE = "/backend";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });
  if (!response.ok) {
    let detail = `Request failed with status ${response.status}`;
    try {
      const payload = (await response.json()) as { detail?: string };
      if (payload.detail) {
        detail = payload.detail;
      }
    } catch {
      // Keep the default status message when the body is not JSON.
    }
    throw new Error(detail);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export function getOverview(): Promise<Overview> {
  return request<Overview>("/api/overview");
}

export function getModels(): Promise<RegisteredModel[]> {
  return request<RegisteredModel[]>("/api/models");
}

export function promoteVersion(
  modelId: number,
  versionId: number,
  targetStage: StageName,
): Promise<StageTransition> {
  return request<StageTransition>(`/api/models/${modelId}/versions/${versionId}/promote`, {
    method: "POST",
    body: JSON.stringify({ target_stage: targetStage }),
  });
}

export function rollbackModel(modelId: number): Promise<StageTransition> {
  return request<StageTransition>(`/api/models/${modelId}/rollback`, {
    method: "POST",
  });
}

export function getExperiments(): Promise<Experiment[]> {
  return request<Experiment[]>("/api/experiments");
}

export function compareRuns(runIds: number[]): Promise<CompareRuns> {
  return request<CompareRuns>("/api/experiments/compare", {
    method: "POST",
    body: JSON.stringify({ run_ids: runIds }),
  });
}

export function getLatestDrift(): Promise<DriftBatch | null> {
  return request<DriftBatch | null>("/api/drift/latest");
}

export function getDriftHistory(): Promise<DriftHistoryPoint[]> {
  return request<DriftHistoryPoint[]>("/api/drift/history");
}

export function simulateDrift(
  intensity: DriftIntensity,
  sampleSize = 2500,
): Promise<DriftBatch> {
  return request<DriftBatch>("/api/drift/simulate", {
    method: "POST",
    body: JSON.stringify({ intensity, sample_size: sampleSize }),
  });
}

export function driftStreamUrl(intensity: DriftIntensity, sampleSize = 2500): string {
  const params = new URLSearchParams({
    intensity,
    sample_size: String(sampleSize),
  });
  const streamBase = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";
  return `${streamBase}/api/drift/simulate/stream?${params.toString()}`;
}

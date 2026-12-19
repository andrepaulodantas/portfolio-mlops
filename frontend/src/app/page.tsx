"use client";

import { useEffect, useState } from "react";
import { DriftHistoryChart } from "@/components/DriftCharts";
import { DriftTable } from "@/components/DriftTable";
import { ExperimentChart } from "@/components/ExperimentChart";
import { KpiCard } from "@/components/KpiCard";
import { RegistryTable } from "@/components/RegistryTable";
import { DriftBadge } from "@/components/StatusBadge";
import { getDriftHistory, getExperiments, getLatestDrift, getModels, getOverview } from "@/lib/api";
import { formatLatency, formatNumber, formatPercent } from "@/lib/format";
import type {
  DriftBatch,
  DriftHistoryPoint,
  Experiment,
  Overview,
  RegisteredModel,
} from "@/lib/types";

export default function OverviewPage() {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [models, setModels] = useState<RegisteredModel[]>([]);
  const [experiments, setExperiments] = useState<Experiment[]>([]);
  const [drift, setDrift] = useState<DriftBatch | null>(null);
  const [history, setHistory] = useState<DriftHistoryPoint[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [overviewData, modelData, experimentData, driftData, historyData] = await Promise.all([
          getOverview(),
          getModels(),
          getExperiments(),
          getLatestDrift(),
          getDriftHistory(),
        ]);
        if (cancelled) {
          return;
        }
        setOverview(overviewData);
        setModels(modelData);
        setExperiments(experimentData);
        setDrift(driftData);
        setHistory(historyData);
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Unable to load dashboard data.");
        }
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  const featuredRuns = experiments.find((item) => item.name === "fraud-detector-hpo")?.runs ?? [];
  const driftTone =
    overview?.latest_drift_status === "critical"
      ? "critical"
      : overview?.latest_drift_status === "warning"
        ? "warning"
        : "accent";

  if (error) {
    return <p className="rounded-xl border border-rose-400/30 bg-rose-400/10 p-4 text-rose-200">{error}</p>;
  }

  if (!overview) {
    return <p className="text-slate-400">Loading PulseML catalog…</p>;
  }

  return (
    <div className="space-y-3">
      <section className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="Production models"
          value={String(overview.production_models)}
          hint={`${overview.registered_models} registered families`}
          tone="accent"
        />
        <KpiCard
          label="Production ROC-AUC"
          value={formatPercent(overview.production_roc_auc)}
          hint={`Accuracy ${formatPercent(overview.production_accuracy)}`}
        />
        <KpiCard
          label="P95 latency"
          value={formatLatency(overview.production_p95_latency_ms)}
          hint={`${overview.run_count} tracked training runs`}
        />
        <KpiCard
          label="Drift alerts"
          value={String(overview.open_drift_alerts)}
          hint={`Max PSI ${formatNumber(overview.latest_max_psi)} · KS ${formatNumber(overview.latest_max_ks)}`}
          tone={driftTone}
        />
      </section>

      <section className="grid gap-3 xl:grid-cols-[1.35fr_1fr]">
        <div className="panel p-4">
          <div className="mb-2 flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold">Model registry</h2>
              <p className="text-xs text-slate-400">Staging, Production, and Archived versions across the fleet.</p>
            </div>
          </div>
          <RegistryTable models={models} compact />
        </div>
        <div className="panel p-4">
          <div className="mb-2 flex items-center justify-between">
            <div>
              <h2 className="text-lg font-semibold">Latest drift batch</h2>
              <p className="text-sm text-slate-400">
                {drift ? `${drift.model_name} v${drift.model_version} · ${drift.batch_label}` : "No batch yet"}
              </p>
            </div>
            <DriftBadge status={drift?.overall_status ?? null} />
          </div>
          {drift ? <DriftTable metrics={drift.metrics} /> : <p className="text-slate-400">No drift metrics available.</p>}
        </div>
      </section>

      <section className="grid gap-3 xl:grid-cols-2">
        <div className="panel p-4">
          <h2 className="text-base font-semibold">Fraud detector hyperparameter sweep</h2>
          <p className="mb-2 text-xs text-slate-400">Accuracy, F1, and ROC-AUC across completed experiment runs.</p>
          <ExperimentChart runs={featuredRuns} />
        </div>
        <div className="panel p-4">
          <h2 className="text-base font-semibold">Drift history</h2>
          <p className="mb-2 text-xs text-slate-400">Maximum PSI and KS statistic for each monitoring batch.</p>
          <DriftHistoryChart history={history} />
        </div>
      </section>
    </div>
  );
}

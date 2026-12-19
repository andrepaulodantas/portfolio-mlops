"use client";

import { useEffect, useMemo, useState } from "react";
import { DriftFeatureChart, DriftHistoryChart } from "@/components/DriftCharts";
import { DriftTable } from "@/components/DriftTable";
import { DriftBadge } from "@/components/StatusBadge";
import { driftStreamUrl, getDriftHistory, getLatestDrift } from "@/lib/api";
import { formatDateTime, formatNumber } from "@/lib/format";
import type { DriftBatch, DriftHistoryPoint, DriftIntensity, DriftMetric } from "@/lib/types";

export default function DriftPage() {
  const [latest, setLatest] = useState<DriftBatch | null>(null);
  const [history, setHistory] = useState<DriftHistoryPoint[]>([]);
  const [liveMetrics, setLiveMetrics] = useState<DriftMetric[]>([]);
  const [intensity, setIntensity] = useState<DriftIntensity>("moderate");
  const [running, setRunning] = useState(false);
  const [statusLine, setStatusLine] = useState("Idle. Latest persisted batch is shown below.");
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    const [batch, points] = await Promise.all([getLatestDrift(), getDriftHistory()]);
    setLatest(batch);
    setHistory(points);
  }

  useEffect(() => {
    void refresh().catch((err: unknown) => {
      setError(err instanceof Error ? err.message : "Unable to load drift telemetry.");
    });
  }, []);

  const visibleMetrics = useMemo(() => {
    if (liveMetrics.length > 0) {
      return liveMetrics;
    }
    return latest?.metrics ?? [];
  }, [latest, liveMetrics]);

  function startSimulation() {
    setRunning(true);
    setError(null);
    setLiveMetrics([]);
    setStatusLine(`Scoring a ${intensity} live batch against the Production model…`);

    let completed = false;
    const source = new EventSource(driftStreamUrl(intensity, 2500));

    source.addEventListener("start", (event) => {
      const payload = JSON.parse((event as MessageEvent).data) as {
        model_name: string;
        model_version: number;
        sample_size: number;
      };
      setStatusLine(
        `Streaming PSI and KS scores for ${payload.model_name} v${payload.model_version} (${payload.sample_size} rows).`,
      );
    });

    source.addEventListener("feature", (event) => {
      const metric = JSON.parse((event as MessageEvent).data) as DriftMetric;
      setLiveMetrics((current) => [...current, metric]);
    });

    source.addEventListener("complete", (event) => {
      const batch = JSON.parse((event as MessageEvent).data) as DriftBatch;
      completed = true;
      setLatest(batch);
      setLiveMetrics(batch.metrics);
      setStatusLine(`Batch ${batch.batch_label} persisted with status ${batch.overall_status}.`);
      setRunning(false);
      source.close();
      void getDriftHistory().then(setHistory);
    });

    source.addEventListener("error", () => {
      if (!completed) {
        setError("The live drift stream ended unexpectedly.");
      }
      setRunning(false);
      source.close();
    });
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <h2 className="text-2xl font-semibold">Drift monitor</h2>
          <p className="mt-1 text-slate-400">
            Trigger a live scoring batch and watch PSI and KS alerts update as each feature is evaluated.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <select
            value={intensity}
            onChange={(event) => setIntensity(event.target.value as DriftIntensity)}
            className="rounded-xl border border-[#1d2b44] bg-[#0e1626] px-3 py-2 text-sm"
            disabled={running}
          >
            <option value="mild">Mild shift</option>
            <option value="moderate">Moderate shift</option>
            <option value="severe">Severe shift</option>
          </select>
          <button
            type="button"
            onClick={startSimulation}
            disabled={running}
            className="rounded-xl bg-teal-400 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-teal-300 disabled:opacity-60"
          >
            {running ? "Simulation running…" : "Run live drift batch"}
          </button>
        </div>
      </div>
      {error && <p className="rounded-xl border border-rose-400/30 bg-rose-400/10 p-3 text-rose-100">{error}</p>}
      <div className="panel p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-slate-300">{statusLine}</p>
          <DriftBadge status={latest?.overall_status ?? null} />
        </div>
        {latest && (
          <p className="mt-2 text-xs text-slate-500">
            Last batch {latest.batch_label} · {formatDateTime(latest.created_at)} · max PSI{" "}
            {formatNumber(latest.max_psi)} · max KS {formatNumber(latest.max_ks)}
          </p>
        )}
      </div>
      <div className="grid gap-6 xl:grid-cols-2">
        <div className="panel p-5">
          <h3 className="mb-4 text-lg font-semibold">Feature PSI and KS</h3>
          <DriftFeatureChart metrics={visibleMetrics} />
        </div>
        <div className="panel p-5">
          <h3 className="mb-4 text-lg font-semibold">Monitoring history</h3>
          <DriftHistoryChart history={history} />
        </div>
      </div>
      <div className="panel p-5">
        <h3 className="mb-4 text-lg font-semibold">Current feature alerts</h3>
        <DriftTable metrics={visibleMetrics} />
      </div>
    </div>
  );
}

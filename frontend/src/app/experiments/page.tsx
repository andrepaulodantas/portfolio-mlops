"use client";

import { useEffect, useMemo, useState } from "react";
import { ExperimentChart } from "@/components/ExperimentChart";
import { compareRuns, getExperiments } from "@/lib/api";
import { formatLatency, formatPercent } from "@/lib/format";
import type { CompareRuns, Experiment } from "@/lib/types";

export default function ExperimentsPage() {
  const [experiments, setExperiments] = useState<Experiment[]>([]);
  const [selectedExperimentId, setSelectedExperimentId] = useState<number | null>(null);
  const [selectedRunIds, setSelectedRunIds] = useState<number[]>([]);
  const [comparison, setComparison] = useState<CompareRuns | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void getExperiments()
      .then((data) => {
        setExperiments(data);
        if (data[0]) {
          setSelectedExperimentId(data[0].id);
          setSelectedRunIds(data[0].runs.slice(0, 4).map((run) => run.id));
        }
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Unable to load experiments.");
      });
  }, []);

  const selectedExperiment = useMemo(
    () => experiments.find((item) => item.id === selectedExperimentId) ?? null,
    [experiments, selectedExperimentId],
  );

  useEffect(() => {
    if (selectedRunIds.length < 2) {
      setComparison(null);
      return;
    }
    void compareRuns(selectedRunIds)
      .then(setComparison)
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Unable to compare runs.");
      });
  }, [selectedRunIds]);

  function toggleRun(runId: number) {
    setSelectedRunIds((current) => {
      if (current.includes(runId)) {
        return current.filter((id) => id !== runId);
      }
      if (current.length >= 6) {
        return current;
      }
      return [...current, runId];
    });
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold">Experiment tracker</h2>
        <p className="mt-1 text-slate-400">
          Compare hyperparameters and evaluation metrics across completed training runs.
        </p>
      </div>
      {error && <p className="rounded-xl border border-rose-400/30 bg-rose-400/10 p-3 text-rose-100">{error}</p>}
      <div className="flex flex-wrap gap-2">
        {experiments.map((experiment) => (
          <button
            key={experiment.id}
            type="button"
            onClick={() => {
              setSelectedExperimentId(experiment.id);
              setSelectedRunIds(experiment.runs.slice(0, 4).map((run) => run.id));
            }}
            className={`rounded-full px-4 py-2 text-sm ${
              selectedExperimentId === experiment.id
                ? "bg-teal-400/15 text-teal-200"
                : "bg-white/5 text-slate-300 hover:bg-white/10"
            }`}
          >
            {experiment.name}
          </button>
        ))}
      </div>
      {selectedExperiment && (
        <>
          <div className="panel p-5">
            <h3 className="text-lg font-semibold">{selectedExperiment.name}</h3>
            <p className="mb-4 text-sm text-slate-400">{selectedExperiment.description}</p>
            <div className="overflow-x-auto">
              <table className="min-w-full text-left text-sm">
                <thead className="text-xs uppercase tracking-[0.14em] text-slate-500">
                  <tr>
                    <th className="px-3 py-2">Compare</th>
                    <th className="px-3 py-2">Run</th>
                    <th className="px-3 py-2">Accuracy</th>
                    <th className="px-3 py-2">F1</th>
                    <th className="px-3 py-2">ROC-AUC</th>
                    <th className="px-3 py-2">P95 latency</th>
                    <th className="px-3 py-2">Duration</th>
                  </tr>
                </thead>
                <tbody>
                  {selectedExperiment.runs.map((run) => (
                    <tr key={run.id} className="border-t border-[#1d2b44]">
                      <td className="px-3 py-2">
                        <input
                          type="checkbox"
                          checked={selectedRunIds.includes(run.id)}
                          onChange={() => toggleRun(run.id)}
                          aria-label={`Compare ${run.run_name}`}
                        />
                      </td>
                      <td className="px-3 py-2 font-medium text-white">{run.run_name}</td>
                      <td className="px-3 py-2">{formatPercent(run.accuracy)}</td>
                      <td className="px-3 py-2">{formatPercent(run.f1_score)}</td>
                      <td className="px-3 py-2">{formatPercent(run.roc_auc)}</td>
                      <td className="px-3 py-2">{formatLatency(run.p95_latency_ms)}</td>
                      <td className="px-3 py-2">{run.duration_seconds}s</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
          {selectedRunIds.length < 2 && (
            <p className="rounded-xl border border-[#1d2b44] bg-[#0e1626] p-3 text-sm text-slate-300">
              Select at least two runs to compare metrics and hyperparameters.
            </p>
          )}
          {comparison && (
            <div className="grid gap-6 xl:grid-cols-[1.2fr_1fr]">
              <div className="panel p-5">
                <h3 className="mb-4 text-lg font-semibold">Metric comparison</h3>
                <ExperimentChart runs={comparison.runs} />
              </div>
              <div className="panel p-5">
                <h3 className="mb-4 text-lg font-semibold">Hyperparameters</h3>
                <div className="overflow-x-auto">
                  <table className="min-w-full text-left text-sm">
                    <thead className="text-xs uppercase tracking-[0.14em] text-slate-500">
                      <tr>
                        <th className="px-3 py-2">Parameter</th>
                        {comparison.runs.map((run) => (
                          <th key={run.id} className="px-3 py-2">
                            {run.run_name}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {comparison.hyperparameter_keys.map((key) => (
                        <tr key={key} className="border-t border-[#1d2b44]">
                          <td className="px-3 py-2 font-medium text-white">{key}</td>
                          {comparison.runs.map((run) => (
                            <td key={run.id} className="px-3 py-2">
                              {String(run.hyperparameters[key] ?? "—")}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

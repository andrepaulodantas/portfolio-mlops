"use client";

import { StageBadge } from "@/components/StatusBadge";
import { formatLatency, formatPercent } from "@/lib/format";
import type { ModelVersion, RegisteredModel, StageName } from "@/lib/types";

interface RegistryTableProps {
  models: RegisteredModel[];
  busyKey?: string | null;
  compact?: boolean;
  productionOnly?: boolean;
  onPromote?: (model: RegisteredModel, version: ModelVersion, stage: StageName) => void;
  onRollback?: (model: RegisteredModel) => void;
}

export function RegistryTable({
  models,
  busyKey,
  compact = false,
  productionOnly = false,
  onPromote,
  onRollback,
}: RegistryTableProps) {
  const rows = models.flatMap((model) =>
    model.versions
      .filter((version) => (productionOnly ? version.stage === "Production" || version.stage === "Staging" : true))
      .map((version) => ({ model, version })),
  );

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-left text-sm">
        <thead className="text-xs uppercase tracking-[0.14em] text-slate-500">
          <tr>
            <th className="px-3 py-2 font-medium">Model</th>
            <th className="px-3 py-2 font-medium">Version</th>
            <th className="px-3 py-2 font-medium">Stage</th>
            <th className="px-3 py-2 font-medium">ROC-AUC</th>
            <th className="px-3 py-2 font-medium">F1</th>
            {!compact && <th className="px-3 py-2 font-medium">Accuracy</th>}
            <th className="px-3 py-2 font-medium">P95 latency</th>
            {!compact && onPromote && <th className="px-3 py-2 font-medium">Actions</th>}
          </tr>
        </thead>
        <tbody>
          {rows.map(({ model, version }) => {
            const key = `${model.id}-${version.id}`;
            return (
              <tr key={key} className="border-t border-[#1d2b44] text-slate-200">
                <td className={`px-3 ${compact ? "py-1.5" : "py-3"}`}>
                  <div className="font-medium text-white">{model.name}</div>
                  {!compact && <div className="text-xs text-slate-500">{model.framework}</div>}
                </td>
                <td className={`px-3 ${compact ? "py-1.5" : "py-3"}`}>v{version.version}</td>
                <td className={`px-3 ${compact ? "py-1.5" : "py-3"}`}>
                  <StageBadge stage={version.stage} />
                </td>
                <td className={`px-3 ${compact ? "py-1.5" : "py-3"}`}>{formatPercent(version.roc_auc)}</td>
                <td className={`px-3 ${compact ? "py-1.5" : "py-3"}`}>{formatPercent(version.f1_score)}</td>
                {!compact && <td className="px-3 py-3">{formatPercent(version.accuracy)}</td>}
                <td className={`px-3 ${compact ? "py-1.5" : "py-3"}`}>{formatLatency(version.p95_latency_ms)}</td>
                {!compact && onPromote && (
                  <td className="px-3 py-3">
                    <div className="flex flex-wrap gap-2">
                      {version.stage !== "Production" && (
                        <button
                          type="button"
                          disabled={busyKey === key}
                          onClick={() => onPromote(model, version, "Production")}
                          className="rounded-lg bg-teal-400/15 px-2.5 py-1 text-xs font-medium text-teal-200 hover:bg-teal-400/25 disabled:opacity-50"
                        >
                          Promote
                        </button>
                      )}
                      {version.stage !== "Staging" && version.stage !== "Production" && (
                        <button
                          type="button"
                          disabled={busyKey === key}
                          onClick={() => onPromote(model, version, "Staging")}
                          className="rounded-lg bg-sky-400/15 px-2.5 py-1 text-xs font-medium text-sky-200 hover:bg-sky-400/25 disabled:opacity-50"
                        >
                          Stage
                        </button>
                      )}
                      {version.stage === "Production" && onRollback && (
                        <button
                          type="button"
                          disabled={busyKey === `rollback-${model.id}`}
                          onClick={() => onRollback(model)}
                          className="rounded-lg bg-amber-400/15 px-2.5 py-1 text-xs font-medium text-amber-200 hover:bg-amber-400/25 disabled:opacity-50"
                        >
                          Rollback
                        </button>
                      )}
                      {version.stage !== "Archived" && version.stage !== "Production" && (
                        <button
                          type="button"
                          disabled={busyKey === key}
                          onClick={() => onPromote(model, version, "Archived")}
                          className="rounded-lg bg-white/5 px-2.5 py-1 text-xs font-medium text-slate-300 hover:bg-white/10 disabled:opacity-50"
                        >
                          Archive
                        </button>
                      )}
                    </div>
                  </td>
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

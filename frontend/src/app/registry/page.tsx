"use client";

import { useCallback, useEffect, useState } from "react";
import { RegistryTable } from "@/components/RegistryTable";
import { getModels, promoteVersion, rollbackModel } from "@/lib/api";
import type { ModelVersion, RegisteredModel, StageName } from "@/lib/types";

export default function RegistryPage() {
  const [models, setModels] = useState<RegisteredModel[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busyKey, setBusyKey] = useState<string | null>(null);

  const load = useCallback(async () => {
    const data = await getModels();
    setModels(data);
  }, []);

  useEffect(() => {
    void load().catch((err: unknown) => {
      setError(err instanceof Error ? err.message : "Unable to load the model registry.");
    });
  }, [load]);

  async function handlePromote(model: RegisteredModel, version: ModelVersion, stage: StageName) {
    setBusyKey(`${model.id}-${version.id}`);
    setError(null);
    try {
      const result = await promoteVersion(model.id, version.id, stage);
      setNotice(result.message);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Promotion failed.");
    } finally {
      setBusyKey(null);
    }
  }

  async function handleRollback(model: RegisteredModel) {
    setBusyKey(`rollback-${model.id}`);
    setError(null);
    try {
      const result = await rollbackModel(model.id);
      setNotice(result.message);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Rollback failed.");
    } finally {
      setBusyKey(null);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold">Model registry</h2>
        <p className="mt-1 text-slate-400">
          Promote challengers to Production, move candidates into Staging, or roll back the serving version.
        </p>
      </div>
      {notice && <p className="rounded-xl border border-teal-400/30 bg-teal-400/10 p-3 text-teal-100">{notice}</p>}
      {error && <p className="rounded-xl border border-rose-400/30 bg-rose-400/10 p-3 text-rose-100">{error}</p>}
      <div className="grid gap-4 md:grid-cols-3">
        {models.map((model) => (
          <div key={model.id} className="panel p-4">
            <p className="text-sm text-slate-400">{model.owner}</p>
            <h3 className="mt-1 text-lg font-semibold">{model.name}</h3>
            <p className="mt-2 text-sm text-slate-400">{model.description}</p>
            <p className="mt-3 text-xs uppercase tracking-[0.14em] text-slate-500">
              Production v{model.production_version ?? "—"} · Staging v{model.staging_version ?? "—"}
            </p>
          </div>
        ))}
      </div>
      <div className="panel p-5">
        <RegistryTable
          models={models}
          busyKey={busyKey}
          onPromote={handlePromote}
          onRollback={handleRollback}
        />
      </div>
    </div>
  );
}

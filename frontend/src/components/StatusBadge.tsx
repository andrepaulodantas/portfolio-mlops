import type { DriftStatus, StageName } from "@/lib/types";

const STAGE_STYLES: Record<StageName, string> = {
  Production: "bg-emerald-400/15 text-emerald-300 border-emerald-400/30",
  Staging: "bg-sky-400/15 text-sky-300 border-sky-400/30",
  Archived: "bg-slate-400/10 text-slate-300 border-slate-400/20",
};

const DRIFT_STYLES: Record<DriftStatus, string> = {
  stable: "bg-emerald-400/15 text-emerald-300 border-emerald-400/30",
  warning: "bg-amber-400/15 text-amber-300 border-amber-400/30",
  critical: "bg-rose-400/15 text-rose-300 border-rose-400/30",
};

export function StageBadge({ stage }: { stage: StageName | string }) {
  const style = STAGE_STYLES[stage as StageName] ?? STAGE_STYLES.Archived;
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${style}`}>
      {stage}
    </span>
  );
}

export function DriftBadge({ status }: { status: DriftStatus | string | null }) {
  if (!status) {
    return (
      <span className="inline-flex items-center rounded-full border border-slate-500/30 px-2.5 py-0.5 text-xs text-slate-300">
        Unknown
      </span>
    );
  }
  const style = DRIFT_STYLES[status as DriftStatus] ?? DRIFT_STYLES.stable;
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${style}`}>
      {status}
    </span>
  );
}

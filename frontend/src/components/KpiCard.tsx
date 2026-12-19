interface KpiCardProps {
  label: string;
  value: string;
  hint: string;
  tone?: "default" | "accent" | "warning" | "critical";
}

const TONE_CLASS = {
  default: "text-white",
  accent: "text-teal-300",
  warning: "text-amber-300",
  critical: "text-rose-300",
};

export function KpiCard({ label, value, hint, tone = "default" }: KpiCardProps) {
  return (
    <div className="panel px-4 py-3">
      <p className="text-[11px] uppercase tracking-[0.16em] text-slate-400">{label}</p>
      <p className={`mt-1 text-xl font-semibold ${TONE_CLASS[tone]}`}>{value}</p>
      <p className="mt-0.5 text-xs text-slate-400">{hint}</p>
    </div>
  );
}

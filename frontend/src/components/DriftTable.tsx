import { DriftBadge } from "@/components/StatusBadge";
import { formatNumber, titleCaseFeature } from "@/lib/format";
import type { DriftMetric } from "@/lib/types";

export function DriftTable({ metrics }: { metrics: DriftMetric[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-left text-sm">
        <thead className="text-xs uppercase tracking-[0.14em] text-slate-500">
          <tr>
            <th className="px-3 py-2 font-medium">Feature</th>
            <th className="px-3 py-2 font-medium">PSI</th>
            <th className="px-3 py-2 font-medium">KS</th>
            <th className="px-3 py-2 font-medium">p-value</th>
            <th className="px-3 py-2 font-medium">Status</th>
          </tr>
        </thead>
        <tbody>
          {metrics.map((metric) => (
            <tr key={metric.feature_name} className="border-t border-[#1d2b44]">
              <td className="px-3 py-1.5">
                <div className="whitespace-nowrap font-medium text-white">{titleCaseFeature(metric.feature_name)}</div>
              </td>
              <td className="px-3 py-1.5">{formatNumber(metric.psi)}</td>
              <td className="px-3 py-1.5">{formatNumber(metric.ks_statistic)}</td>
              <td className="px-3 py-1.5">{formatNumber(metric.ks_pvalue, 4)}</td>
              <td className="px-3 py-1.5">
                <DriftBadge status={metric.status} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { titleCaseFeature } from "@/lib/format";
import type { DriftHistoryPoint, DriftMetric } from "@/lib/types";

export function DriftHistoryChart({ history }: { history: DriftHistoryPoint[] }) {
  const data = history.map((point) => ({
    name: point.batch_label.replace("monitor-", "").replace("live-", ""),
    psi: Number(point.max_psi.toFixed(3)),
    ks: Number(point.max_ks.toFixed(3)),
  }));

  return (
    <div className="h-44 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 8 }}>
          <CartesianGrid stroke="#1d2b44" vertical={false} />
          <XAxis dataKey="name" tick={{ fill: "#8ea0bb", fontSize: 11 }} />
          <YAxis tick={{ fill: "#8ea0bb", fontSize: 11 }} />
          <Tooltip
            contentStyle={{ background: "#0e1626", border: "1px solid #1d2b44", borderRadius: 12 }}
            labelStyle={{ color: "#e8eef8" }}
          />
          <Legend />
          <Line type="monotone" dataKey="psi" name="Max PSI" stroke="#3ee0c5" strokeWidth={2} dot={{ r: 3 }} />
          <Line type="monotone" dataKey="ks" name="Max KS" stroke="#5b8cff" strokeWidth={2} dot={{ r: 3 }} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function DriftFeatureChart({ metrics }: { metrics: DriftMetric[] }) {
  const data = metrics.map((metric) => ({
    name: titleCaseFeature(metric.feature_name),
    psi: Number(metric.psi.toFixed(3)),
    ks: Number(metric.ks_statistic.toFixed(3)),
  }));

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 8, right: 12, left: 24, bottom: 8 }}>
          <CartesianGrid stroke="#1d2b44" horizontal={false} />
          <XAxis type="number" tick={{ fill: "#8ea0bb", fontSize: 11 }} />
          <YAxis type="category" dataKey="name" width={148} interval={0} tick={{ fill: "#8ea0bb", fontSize: 11 }} />
          <Tooltip
            contentStyle={{ background: "#0e1626", border: "1px solid #1d2b44", borderRadius: 12 }}
            labelStyle={{ color: "#e8eef8" }}
          />
          <Legend />
          <Bar dataKey="psi" name="PSI" fill="#3ee0c5" radius={[0, 4, 4, 0]} />
          <Bar dataKey="ks" name="KS statistic" fill="#5b8cff" radius={[0, 4, 4, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ExperimentRun } from "@/lib/types";

export function ExperimentChart({ runs }: { runs: ExperimentRun[] }) {
  const data = runs.map((run) => ({
    name: run.run_name.replace("hpo-", "").replace("ablation-", "").replace("gb-", "").replace("rf-", ""),
    accuracy: Number((run.accuracy * 100).toFixed(2)),
    f1: Number((run.f1_score * 100).toFixed(2)),
    rocAuc: Number((run.roc_auc * 100).toFixed(2)),
  }));

  return (
    <div className="h-44 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 8 }}>
          <CartesianGrid stroke="#1d2b44" vertical={false} />
          <XAxis dataKey="name" tick={{ fill: "#8ea0bb", fontSize: 10 }} interval={0} angle={-20} textAnchor="end" height={48} />
          <YAxis domain={[70, 100]} tick={{ fill: "#8ea0bb", fontSize: 11 }} />
          <Tooltip
            contentStyle={{ background: "#0e1626", border: "1px solid #1d2b44", borderRadius: 12 }}
            labelStyle={{ color: "#e8eef8" }}
          />
          <Legend />
          <Bar dataKey="accuracy" name="Accuracy" fill="#5b8cff" radius={[4, 4, 0, 0]} />
          <Bar dataKey="f1" name="F1" fill="#3ee0c5" radius={[4, 4, 0, 0]} />
          <Bar dataKey="rocAuc" name="ROC-AUC" fill="#f5b942" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

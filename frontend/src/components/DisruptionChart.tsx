import React from "react";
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
import type { Recommendation } from "../types";
import { formatIstTime } from "./TrackTimeline";

interface DisruptionChartProps {
  recommendations: Recommendation[];
}

export const DisruptionChart: React.FC<DisruptionChartProps> = ({ recommendations }) => {
  if (recommendations.length === 0) {
    return null;
  }

  const data = recommendations.map((rec) => ({
    name: `#${rec.rank} (${formatIstTime(rec.window_start)}–${formatIstTime(rec.window_end)})`,
    "Train Priority Impact": rec.score_breakdown.train_priority_impact_score ?? 0,
    "Daytime Peak Penalty": rec.score_breakdown.daytime_peak_penalty ?? 0,
    "Shared Resource Near": rec.score_breakdown.shared_resource_proximity_penalty ?? 0,
    "Boundary / Diversion":
      (rec.score_breakdown.midnight_boundary_penalty ?? 0) +
      (rec.score_breakdown.diversion_penalty ?? 0),
    total: rec.disruption_score,
  }));

  return (
    <div className="bg-[#111a2b] border border-[#253552] rounded-xl p-5 space-y-3">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold text-slate-100">
            Disruption Score Breakdown (Lower is Better)
          </h3>
          <p className="text-xs text-slate-400">
            Comparing the top feasible maintenance windows using prototype priority weights and
            operational penalties.
          </p>
        </div>
      </div>

      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis dataKey="name" tick={{ fill: "#cbd5e1", fontSize: 11 }} />
            <YAxis tick={{ fill: "#cbd5e1", fontSize: 11 }} />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0f172a",
                borderColor: "#334155",
                color: "#f8fafc",
                fontSize: "12px",
              }}
            />
            <Legend wrapperStyle={{ fontSize: "11px" }} />
            <Bar dataKey="Train Priority Impact" stackId="a" fill="#38bdf8" />
            <Bar dataKey="Daytime Peak Penalty" stackId="a" fill="#f59e0b" />
            <Bar dataKey="Shared Resource Near" stackId="a" fill="#fb7185" />
            <Bar dataKey="Boundary / Diversion" stackId="a" fill="#a78bfa" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};

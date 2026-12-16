import React from "react";
import type { Recommendation, ScheduleItem } from "../types";

interface TrackTimelineProps {
  serviceDate: string;
  schedules: ScheduleItem[];
  recommendations?: Recommendation[];
  selectedWindowStart?: string;
  clearanceBefore?: number;
  clearanceAfter?: number;
}

function toDayMinutes(isoStr: string, serviceDate: string): number {
  const dayStart = new Date(`${serviceDate}T00:00:00+05:30`).getTime();
  const target = new Date(isoStr).getTime();
  return (target - dayStart) / 60000;
}

export function formatIstTime(isoStr: string): string {
  if (!isoStr) return "—";
  const d = new Date(isoStr);
  if (Number.isNaN(d.getTime())) return isoStr;
  return d.toLocaleTimeString("en-IN", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
}

const HOUR_TICKS = [0, 3, 6, 9, 12, 15, 18, 21, 24];

export const TrackTimeline: React.FC<TrackTimelineProps> = ({
  serviceDate,
  schedules,
  recommendations = [],
  selectedWindowStart,
  clearanceBefore = 15,
  clearanceAfter = 15,
}) => {
  const renderTrackRow = (trackId: "TRK_A" | "TRK_B", label: string, sublabel: string) => {
    const trackOccupancies = schedules.flatMap((s) =>
      s.occupancies
        .filter((o) => o.track_id === trackId)
        .map((o) => ({
          ...o,
          trainNumber: s.train_number,
          trainName: s.train_name,
          category: s.train_category,
          priority: s.priority_weight,
        }))
    );

    return (
      <div className="space-y-1.5">
        <div className="flex items-center justify-between text-xs">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-slate-200">{label}</span>
            <span className="text-slate-400">{sublabel}</span>
          </div>
          <span className="text-slate-400">{trackOccupancies.length} occupancy interval(s)</span>
        </div>

        <div className="relative h-14 rounded-lg bg-[#09111f] border border-[#24344f] overflow-hidden">
          {/* Hour grid lines */}
          {HOUR_TICKS.map((hr) => (
            <div
              key={hr}
              className="absolute top-0 bottom-0 border-l border-slate-800/80"
              style={{ left: `${(hr / 24) * 100}%` }}
            />
          ))}

          {/* Recommended windows overlay on Track A */}
          {trackId === "TRK_A" &&
            recommendations.map((rec) => {
              const sMin = Math.max(0, toDayMinutes(rec.window_start, serviceDate));
              const eMin = Math.min(1440, toDayMinutes(rec.window_end, serviceDate));
              const bufS = Math.max(0, sMin - clearanceBefore);
              const bufE = Math.min(1440, eMin + clearanceAfter);
              const isSelected = selectedWindowStart === rec.window_start;
              return (
                <React.Fragment key={rec.rank}>
                  <div
                    title={`Buffer zone for Rank #${rec.rank}`}
                    className="absolute top-1 bottom-1 rounded bg-emerald-500/10 border border-dashed border-emerald-400/40"
                    style={{
                      left: `${(bufS / 1440) * 100}%`,
                      width: `${Math.max(0.5, ((bufE - bufS) / 1440) * 100)}%`,
                    }}
                  />
                  <div
                    title={`Rank #${rec.rank}: ${formatIstTime(rec.window_start)}–${formatIstTime(
                      rec.window_end
                    )} (Score ${rec.disruption_score})`}
                    className={`absolute top-1.5 bottom-1.5 rounded flex items-center justify-center text-[10px] font-bold px-1 truncate ${
                      isSelected || rec.rank === 1
                        ? "bg-emerald-500/35 border border-emerald-400 text-emerald-100"
                        : "bg-sky-500/25 border border-sky-400/70 text-sky-100"
                    }`}
                    style={{
                      left: `${(sMin / 1440) * 100}%`,
                      width: `${Math.max(1.2, ((eMin - sMin) / 1440) * 100)}%`,
                    }}
                  >
                    #{rec.rank}
                  </div>
                </React.Fragment>
              );
            })}

          {/* Train occupancy & shared crossover intervals */}
          {trackOccupancies.map((occ) => {
            const sMin = Math.max(0, toDayMinutes(occ.occupancy_start, serviceDate));
            const eMin = Math.min(1440, toDayMinutes(occ.occupancy_end, serviceDate));
            if (eMin <= 0 || sMin >= 1440) return null;
            const isShared = occ.occupancy_type === "SHARED_CROSSOVER";
            const widthPct = Math.max(0.8, ((eMin - sMin) / 1440) * 100);
            return (
              <div
                key={occ.occupancy_id}
                title={`${occ.trainNumber} (${occ.occupancy_type}): ${formatIstTime(
                  occ.occupancy_start
                )}–${formatIstTime(occ.occupancy_end)}`}
                className={`absolute top-2 bottom-2 rounded border ${
                  isShared
                    ? "bg-amber-500/60 border-amber-300 text-amber-950"
                    : trackId === "TRK_A"
                    ? "bg-rose-500/70 border-rose-300/80 text-white"
                    : "bg-indigo-500/65 border-indigo-300/70 text-white"
                } flex items-center justify-center text-[9px] font-semibold overflow-hidden`}
                style={{
                  left: `${(sMin / 1440) * 100}%`,
                  width: `${widthPct}%`,
                }}
              >
                {widthPct > 2 ? occ.trainNumber : ""}
              </div>
            );
          })}
        </div>
      </div>
    );
  };

  return (
    <div className="bg-[#111a2b] border border-[#253552] rounded-xl p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-slate-100">
            24-Hour Track Occupancy & Maintenance Window Timeline ({serviceDate} IST)
          </h3>
          <p className="text-xs text-slate-400">
            Visualizing estimated Track A/B occupancies, shared crossover conflicts, and feasible
            Track A maintenance blocks.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-300">
          <span className="flex items-center gap-1.5">
            <span className="w-3 h-3 rounded bg-rose-500/80 inline-block" /> Track A Occupancy
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-3 h-3 rounded bg-amber-500/80 inline-block" /> Shared Crossover
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-3 h-3 rounded bg-indigo-500/80 inline-block" /> Track B (Operational)
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-3 h-3 rounded bg-emerald-500/50 border border-emerald-400 inline-block" />{" "}
            Recommended Block
          </span>
        </div>
      </div>

      <div className="space-y-4">
        {renderTrackRow("TRK_A", "Track A (Maintenance Target)", "Blocks evaluated here")}
        {renderTrackRow("TRK_B", "Track B (Adjacent Line)", "Continues normal operations")}
      </div>

      <div className="relative h-5 text-[10px] text-slate-400">
        {HOUR_TICKS.map((hr) => (
          <span
            key={hr}
            className="absolute -translate-x-1/2"
            style={{ left: `${(hr / 24) * 100}%` }}
          >
            {String(hr).padStart(2, "0")}:00
          </span>
        ))}
      </div>
    </div>
  );
};

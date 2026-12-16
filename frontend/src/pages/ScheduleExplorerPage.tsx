import React, { useEffect, useState } from "react";
import { api } from "../api/client";
import type { ScheduleItem } from "../types";
import { formatIstTime } from "../components/TrackTimeline";
import { provenanceTone, StatusBadge } from "../components/StatusBadge";

export const ScheduleExplorerPage: React.FC = () => {
  const [schedules, setSchedules] = useState<ScheduleItem[]>([]);
  const [serviceDate, setServiceDate] = useState("2026-12-17");
  const [trackFilter, setTrackFilter] = useState("ALL");
  const [searchTerm, setSearchTerm] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    api
      .getSchedules({
        service_date: serviceDate,
        track_id: trackFilter === "ALL" ? undefined : trackFilter,
      })
      .then(setSchedules)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load schedules"))
      .finally(() => setLoading(false));
  }, [serviceDate, trackFilter]);

  const filtered = schedules.filter((item) => {
    const q = searchTerm.trim().toLowerCase();
    if (!q) return true;
    return (
      item.train_number.toLowerCase().includes(q) ||
      item.train_name.toLowerCase().includes(q) ||
      item.train_category.toLowerCase().includes(q) ||
      item.movement_id.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white">Train Schedule Explorer</h2>
          <p className="text-xs text-slate-400">
            Synthetic demonstration movements with assigned physical tracks, estimated occupancy,
            and provenance classifications.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search train number or name..."
            className="bg-[#111a2b] border border-[#253552] rounded-lg px-3 py-1.5 text-xs text-white"
          />
          <select
            value={serviceDate}
            onChange={(e) => setServiceDate(e.target.value)}
            className="bg-[#111a2b] border border-[#253552] rounded-lg px-3 py-1.5 text-xs text-white"
          >
            <option value="2026-12-17">2026-12-17</option>
            <option value="2026-12-18">2026-12-18</option>
          </select>
          <select
            value={trackFilter}
            onChange={(e) => setTrackFilter(e.target.value)}
            className="bg-[#111a2b] border border-[#253552] rounded-lg px-3 py-1.5 text-xs text-white"
          >
            <option value="ALL">All Physical Tracks</option>
            <option value="TRK_A">Track A (TRK_A)</option>
            <option value="TRK_B">Track B (TRK_B)</option>
          </select>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-200 text-sm">
          {error}
        </div>
      )}

      <div className="bg-[#111a2b] border border-[#253552] rounded-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#0d1526] border-b border-[#253552] text-slate-400">
              <tr>
                <th className="py-3 px-4">Train</th>
                <th className="py-3 px-4">Category (Weight)</th>
                <th className="py-3 px-4">Direction</th>
                <th className="py-3 px-4">Physical Track</th>
                <th className="py-3 px-4">Scheduled Entry → Exit (IST)</th>
                <th className="py-3 px-4">Estimated Occupancy</th>
                <th className="py-3 px-4">Provenance</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1d2b44]">
              {loading ? (
                <tr>
                  <td colSpan={7} className="py-6 text-center text-slate-400">
                    Loading schedules...
                  </td>
                </tr>
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-6 text-center text-slate-400">
                    No matching train movements found.
                  </td>
                </tr>
              ) : (
                filtered.map((item) => (
                  <tr key={item.movement_id} className="hover:bg-[#162238]/60">
                    <td className="py-3 px-4">
                      <div className="font-semibold text-white">{item.train_number}</div>
                      <div className="text-[11px] text-slate-400">{item.train_name}</div>
                    </td>
                    <td className="py-3 px-4">
                      <div className="text-slate-200">{item.train_category}</div>
                      <div className="text-[11px] text-slate-400">
                        Priority {item.priority_weight} · {item.movement_type}
                      </div>
                    </td>
                    <td className="py-3 px-4 text-slate-300">{item.direction}</td>
                    <td className="py-3 px-4">
                      <StatusBadge
                        label={item.assigned_track_id}
                        tone={item.assigned_track_id === "TRK_A" ? "blue" : "slate"}
                      />
                      {item.shared_resource_id && (
                        <div className="mt-1 text-[10px] text-amber-300">
                          Shared: {item.shared_resource_id}
                        </div>
                      )}
                    </td>
                    <td className="py-3 px-4 text-slate-200 whitespace-nowrap">
                      {formatIstTime(item.scheduled_entry_time)} →{" "}
                      {formatIstTime(item.scheduled_exit_time)}
                    </td>
                    <td className="py-3 px-4 space-y-1">
                      {item.occupancies.map((occ) => (
                        <div key={occ.occupancy_id} className="text-[11px] text-slate-300">
                          <span className="font-medium">{occ.track_id}</span>:{" "}
                          {formatIstTime(occ.occupancy_start)}–{formatIstTime(occ.occupancy_end)}{" "}
                          <span className="text-slate-400">({occ.occupancy_type})</span>
                        </div>
                      ))}
                    </td>
                    <td className="py-3 px-4 space-y-1">
                      <StatusBadge
                        label={item.simulation_status}
                        tone={provenanceTone(item.simulation_status)}
                      />
                      <div className="text-[10px] text-slate-400">
                        Track assign: {item.verification_status}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

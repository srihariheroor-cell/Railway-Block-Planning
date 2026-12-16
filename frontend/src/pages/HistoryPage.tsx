import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ExternalLink } from "lucide-react";
import { api } from "../api/client";
import type { MaintenanceRequest } from "../types";
import { formatIstTime } from "../components/TrackTimeline";
import { requestStatusTone, StatusBadge } from "../components/StatusBadge";

export const HistoryPage: React.FC = () => {
  const [requests, setRequests] = useState<MaintenanceRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getMaintenanceRequests()
      .then(setRequests)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load history"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">Maintenance Request History</h2>
          <p className="text-xs text-slate-400">
            All persisted maintenance requests, selected windows, and optimization statuses.
          </p>
        </div>
        <Link
          to="/new-request"
          className="px-3.5 py-2 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold text-xs"
        >
          + New Request
        </Link>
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
                <th className="py-3 px-4">Request ID</th>
                <th className="py-3 px-4">Track & Date</th>
                <th className="py-3 px-4">Type & Duration</th>
                <th className="py-3 px-4">Buffers (Before/After)</th>
                <th className="py-3 px-4">Selected Window (IST)</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1d2b44]">
              {loading ? (
                <tr>
                  <td colSpan={7} className="py-6 text-center text-slate-400">
                    Loading maintenance history...
                  </td>
                </tr>
              ) : requests.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-6 text-center text-slate-400">
                    No maintenance requests recorded yet.
                  </td>
                </tr>
              ) : (
                requests.map((req) => (
                  <tr key={req.request_id} className="hover:bg-[#162238]/60">
                    <td className="py-3 px-4 font-semibold text-white">
                      <div>{req.request_id}</div>
                      {req.notes && (
                        <div className="text-[11px] font-normal text-slate-400 max-w-xs truncate">
                          {req.notes}
                        </div>
                      )}
                    </td>
                    <td className="py-3 px-4 text-slate-200">
                      {req.track_id} · {req.maintenance_date}
                    </td>
                    <td className="py-3 px-4 text-slate-200">
                      {req.maintenance_type} ({req.duration_minutes}m)
                    </td>
                    <td className="py-3 px-4 text-slate-300">
                      {req.clearance_before_minutes}m / {req.clearance_after_minutes}m
                    </td>
                    <td className="py-3 px-4 text-emerald-300 font-medium">
                      {req.selected_window_start
                        ? `${formatIstTime(req.selected_window_start)}–${formatIstTime(
                            req.selected_window_end
                          )}`
                        : "Not selected"}
                    </td>
                    <td className="py-3 px-4">
                      <StatusBadge label={req.status} tone={requestStatusTone(req.status)} />
                    </td>
                    <td className="py-3 px-4">
                      <Link
                        to={`/recommendations?requestId=${req.request_id}`}
                        className="inline-flex items-center gap-1 text-sky-400 hover:text-sky-300 font-medium"
                      >
                        Recommendations <ExternalLink className="w-3 h-3" />
                      </Link>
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

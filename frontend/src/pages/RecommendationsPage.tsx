import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { AlertTriangle, CheckCircle2, RefreshCw, XCircle } from "lucide-react";
import { api } from "../api/client";
import type { MaintenanceRequest, RecommendationBundle, ScheduleItem } from "../types";
import { DisruptionChart } from "../components/DisruptionChart";
import { formatIstTime, TrackTimeline } from "../components/TrackTimeline";
import { provenanceTone, requestStatusTone, StatusBadge } from "../components/StatusBadge";

export const RecommendationsPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [requests, setRequests] = useState<MaintenanceRequest[]>([]);
  const [selectedRequestId, setSelectedRequestId] = useState<string>(
    searchParams.get("requestId") ?? ""
  );
  const [bundle, setBundle] = useState<RecommendationBundle | null>(null);
  const [schedules, setSchedules] = useState<ScheduleItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [actionBanner, setActionBanner] = useState<string | null>(null);

  useEffect(() => {
    api
      .getMaintenanceRequests()
      .then((reqs) => {
        setRequests(reqs);
        if (!selectedRequestId && reqs[0]) {
          setSelectedRequestId(reqs[0].request_id);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load requests"));
  }, [selectedRequestId]);

  useEffect(() => {
    if (!selectedRequestId) {
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    setError(null);
    api
      .getRecommendations(selectedRequestId)
      .then(async (recBundle) => {
        if (!active) return;
        setBundle(recBundle);
        const scheds = await api.getSchedules({
          service_date: recBundle.request.maintenance_date,
        });
        if (active) setSchedules(scheds);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load recommendations");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [selectedRequestId]);

  const handleRerun = async () => {
    if (!selectedRequestId) return;
    setBusyAction("rerun");
    setActionBanner(null);
    try {
      const updated = await api.generateRecommendations(selectedRequestId);
      setBundle(updated);
      setActionBanner("Re-evaluated optimization constraints using current database & settings.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Re-optimization failed");
    } finally {
      setBusyAction(null);
    }
  };

  const handleSelectWindow = async (windowStart: string, windowEnd: string) => {
    if (!selectedRequestId) return;
    setBusyAction(windowStart);
    setActionBanner(null);
    try {
      await api.selectMaintenanceWindow(selectedRequestId, windowStart, windowEnd);
      const refreshed = await api.getRecommendations(selectedRequestId);
      setBundle(refreshed);
      setActionBanner(
        `Window ${formatIstTime(windowStart)}–${formatIstTime(windowEnd)} IST marked as selected for official review.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to select window");
    } finally {
      setBusyAction(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white">Maintenance Recommendations</h2>
          <p className="text-xs text-slate-400">
            Best three feasible maintenance windows ranked by disruption score, with transparent
            explanations and infeasibility reasons.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <select
            value={selectedRequestId}
            onChange={(e) => {
              setSelectedRequestId(e.target.value);
              setSearchParams({ requestId: e.target.value });
            }}
            className="bg-[#111a2b] border border-[#253552] rounded-lg px-3 py-2 text-xs text-white"
          >
            {requests.map((r) => (
              <option key={r.request_id} value={r.request_id}>
                {r.request_id} · {r.maintenance_date} · {r.maintenance_type} ({r.duration_minutes}m)
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={handleRerun}
            disabled={!selectedRequestId || busyAction === "rerun"}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-600 text-xs font-medium text-white disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${busyAction === "rerun" ? "animate-spin" : ""}`} />
            Re-run Optimizer
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-200 text-sm">
          {error}
        </div>
      )}

      {actionBanner && (
        <div className="p-3 rounded-xl bg-emerald-500/15 border border-emerald-500/40 text-emerald-200 text-xs">
          {actionBanner}
        </div>
      )}

      {loading && <div className="text-sm text-slate-400">Loading optimization results...</div>}

      {bundle && !loading && (
        <>
          {/* Provenance & Decision-Support Warnings */}
          <div className="bg-amber-500/10 border border-amber-500/40 rounded-xl p-4 space-y-1.5">
            <div className="flex items-center gap-2 text-xs font-semibold text-amber-300">
              <AlertTriangle className="w-4 h-4" />
              <span>Data Provenance & Decision-Support Notice</span>
            </div>
            {bundle.data_provenance_warnings.map((w, idx) => (
              <p key={idx} className="text-xs text-amber-100/90">
                • {w}
              </p>
            ))}
          </div>

          {/* Request Summary Banner */}
          <div className="bg-[#111a2b] border border-[#253552] rounded-xl p-4 flex flex-wrap items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2.5">
                <span className="text-sm font-bold text-white">{bundle.request.request_id}</span>
                <StatusBadge
                  label={bundle.request.status}
                  tone={requestStatusTone(bundle.request.status)}
                />
              </div>
              <div className="text-xs text-slate-300">
                Track: <strong>{bundle.request.track_id}</strong> · Date:{" "}
                <strong>{bundle.request.maintenance_date}</strong> · Duration:{" "}
                <strong>{bundle.request.duration_minutes} min</strong> · Buffers:{" "}
                <strong>
                  {bundle.request.clearance_before_minutes}m before /{" "}
                  {bundle.request.clearance_after_minutes}m after
                </strong>
              </div>
              <div className="text-xs text-slate-400">{bundle.status_message}</div>
            </div>
            {bundle.request.selected_window_start && (
              <div className="px-3.5 py-2 rounded-lg bg-emerald-500/15 border border-emerald-500/40 text-xs text-emerald-200">
                Selected Window:{" "}
                <strong>
                  {formatIstTime(bundle.request.selected_window_start)} –{" "}
                  {formatIstTime(bundle.request.selected_window_end)} IST
                </strong>
              </div>
            )}
          </div>

          {/* Timeline Overlay */}
          <TrackTimeline
            serviceDate={bundle.request.maintenance_date}
            schedules={schedules}
            recommendations={bundle.recommendations}
            selectedWindowStart={bundle.request.selected_window_start}
            clearanceBefore={bundle.request.clearance_before_minutes}
            clearanceAfter={bundle.request.clearance_after_minutes}
          />

          {/* Top 3 Recommendations or No Feasible Window Notice */}
          {bundle.has_feasible_window ? (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
              {bundle.recommendations.map((rec) => {
                const isSelected = bundle.request.selected_window_start === rec.window_start;
                return (
                  <div
                    key={rec.rank}
                    className={`bg-[#111a2b] rounded-xl p-5 border flex flex-col justify-between space-y-4 ${
                      isSelected
                        ? "border-emerald-400 ring-1 ring-emerald-400/50"
                        : "border-[#253552]"
                    }`}
                  >
                    <div className="space-y-3">
                      <div className="flex items-center justify-between">
                        <span className="px-2.5 py-1 rounded bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 text-xs font-bold">
                          Option #{rec.rank}
                        </span>
                        <div className="text-right">
                          <div className="text-[10px] uppercase tracking-wider text-slate-400">
                            Disruption Score
                          </div>
                          <div className="text-lg font-bold text-white">
                            {rec.disruption_score.toFixed(2)}
                          </div>
                        </div>
                      </div>

                      <div>
                        <div className="text-lg font-bold text-emerald-300">
                          {formatIstTime(rec.window_start)} – {formatIstTime(rec.window_end)} IST
                        </div>
                        <div className="text-xs text-slate-400">
                          Duration: {rec.duration_minutes} min · Status: {rec.feasibility_status}
                        </div>
                      </div>

                      <p className="text-xs text-slate-300 leading-relaxed">{rec.explanation}</p>

                      {/* Relevant surrounding train movements */}
                      <div className="space-y-1.5 pt-1">
                        <div className="text-[11px] font-semibold text-slate-300">
                          Nearest Track A / Shared Movements
                        </div>
                        {rec.relevant_movements.length === 0 ? (
                          <div className="text-[11px] text-slate-400">
                            No nearby Track A movements on this horizon.
                          </div>
                        ) : (
                          <div className="space-y-1">
                            {rec.relevant_movements.slice(0, 3).map((m) => (
                              <div
                                key={`${m.movement_id}-${m.occupancy_type}`}
                                className="flex items-center justify-between text-[11px] bg-[#0d1526] px-2.5 py-1.5 rounded border border-[#22304a]"
                              >
                                <span className="text-slate-200">
                                  {m.train_number} ({m.train_category})
                                </span>
                                <span className="text-slate-400">
                                  {formatIstTime(m.occupancy_start)}–{formatIstTime(m.occupancy_end)} ·
                                  gap {m.gap_minutes}m
                                </span>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>

                    <button
                      type="button"
                      disabled={isSelected || busyAction === rec.window_start}
                      onClick={() => handleSelectWindow(rec.window_start, rec.window_end)}
                      className={`w-full py-2 px-3 rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5 transition-colors ${
                        isSelected
                          ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 cursor-default"
                          : "bg-sky-500 hover:bg-sky-400 text-slate-950"
                      }`}
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      {isSelected ? "Selected for Official Review" : "Select This Window"}
                    </button>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="bg-rose-500/10 border border-rose-500/40 rounded-xl p-5 space-y-2">
              <div className="flex items-center gap-2 text-rose-300 font-semibold text-sm">
                <XCircle className="w-5 h-5" />
                <span>No Feasible Maintenance Window Found</span>
              </div>
              <p className="text-xs text-rose-100/90 leading-relaxed">{bundle.status_message}</p>
            </div>
          )}

          {/* Disruption Score Comparison Chart */}
          <DisruptionChart recommendations={bundle.recommendations} />

          {/* Rejected Windows Infeasibility Audit */}
          <div className="bg-[#111a2b] border border-[#253552] rounded-xl p-5 space-y-3">
            <div>
              <h3 className="text-sm font-semibold text-white">
                Rejected Candidate Windows (Infeasibility Explanations)
              </h3>
              <p className="text-xs text-slate-400">
                Sample of 15-minute candidate slots rejected by hard OR-Tools constraints (Track A
                occupancy, clearance buffers, shared crossovers, or missing occupancy coverage).
              </p>
            </div>

            {bundle.rejected_windows.length === 0 ? (
              <div className="text-xs text-emerald-300">
                Zero Track A conflicts detected across the planning horizon.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[#253552] text-slate-400">
                      <th className="py-2 pr-3">Window (IST)</th>
                      <th className="py-2 pr-3">Rejection Reason</th>
                      <th className="py-2 pr-3">Conflicting Trains</th>
                      <th className="py-2">Explanation</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#1d2b44]">
                    {bundle.rejected_windows.map((rej, idx) => (
                      <tr key={idx}>
                        <td className="py-2.5 pr-3 font-medium text-slate-200 whitespace-nowrap">
                          {formatIstTime(rej.window_start)}–{formatIstTime(rej.window_end)}
                        </td>
                        <td className="py-2.5 pr-3">
                          <StatusBadge
                            label={rej.reason_code}
                            tone={
                              rej.reason_code === "SHARED_RESOURCE_CONFLICT"
                                ? "amber"
                                : provenanceTone("UNVERIFIED")
                            }
                          />
                        </td>
                        <td className="py-2.5 pr-3 text-slate-300">
                          {rej.conflicting_trains.join(", ") || "—"}
                        </td>
                        <td className="py-2.5 text-slate-400">{rej.explanation}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
};

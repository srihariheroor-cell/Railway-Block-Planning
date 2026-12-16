import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, ArrowRight, CheckCircle2, Clock, ShieldAlert, Train } from "lucide-react";
import { api } from "../api/client";
import type {
  DataQualitySummary,
  MaintenanceRequest,
  RecommendationBundle,
  ScheduleItem,
  Station,
  Track,
} from "../types";
import { formatIstTime, TrackTimeline } from "../components/TrackTimeline";
import { provenanceTone, requestStatusTone, StatusBadge } from "../components/StatusBadge";

export const DashboardPage: React.FC = () => {
  const [station, setStation] = useState<Station | null>(null);
  const [tracks, setTracks] = useState<Track[]>([]);
  const [schedules, setSchedules] = useState<ScheduleItem[]>([]);
  const [requests, setRequests] = useState<MaintenanceRequest[]>([]);
  const [quality, setQuality] = useState<DataQualitySummary | null>(null);
  const [bundle, setBundle] = useState<RecommendationBundle | null>(null);
  const [selectedDate, setSelectedDate] = useState<string>("2026-12-17");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const [stns, trks, scheds, reqs, dq] = await Promise.all([
          api.getStations(),
          api.getTracks(),
          api.getSchedules({ service_date: selectedDate }),
          api.getMaintenanceRequests(),
          api.getDataQuality(selectedDate),
        ]);
        if (!active) return;
        setStation(stns[0] ?? null);
        setTracks(trks);
        setSchedules(scheds);
        setRequests(reqs);
        setQuality(dq);

        const dateReq = reqs.find((r) => r.maintenance_date === selectedDate) ?? reqs[0];
        if (dateReq) {
          const recBundle = await api.getRecommendations(dateReq.request_id);
          if (active) setBundle(recBundle);
        } else {
          setBundle(null);
        }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Failed to load dashboard");
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [selectedDate]);

  const trackACount = schedules.filter((s) => s.assigned_track_id === "TRK_A").length;
  const trackBCount = schedules.filter((s) => s.assigned_track_id === "TRK_B").length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white">Operations Control Dashboard</h2>
          <p className="text-xs text-slate-400">
            Station overview, Track A/B occupancy, data provenance warnings, and recommended
            maintenance windows.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <label className="text-xs text-slate-300 flex items-center gap-2">
            <span>Service Date:</span>
            <select
              value={selectedDate}
              onChange={(e) => setSelectedDate(e.target.value)}
              className="bg-[#111a2b] border border-[#253552] rounded-lg px-3 py-1.5 text-xs text-white"
            >
              <option value="2026-12-17">2026-12-17 (Standard Demo Day)</option>
              <option value="2026-12-18">2026-12-18 (High-Density / Infeasible Demo)</option>
            </select>
          </label>
          <Link
            to="/new-request"
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold text-xs transition-colors"
          >
            New Maintenance Request <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-200 text-sm">
          {error}
        </div>
      )}

      {/* Data quality warning banner */}
      {quality && quality.warnings.length > 0 && (
        <div className="bg-amber-500/10 border border-amber-500/40 rounded-xl p-4 space-y-2">
          <div className="flex items-center gap-2 text-amber-300 text-sm font-semibold">
            <AlertTriangle className="w-4 h-4" />
            <span>Data-Quality & Provenance Warnings</span>
          </div>
          <ul className="list-disc pl-5 text-xs text-amber-100/90 space-y-1">
            {quality.warnings.map((w, idx) => (
              <li key={idx}>{w}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Top KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="bg-[#111a2b] border border-[#253552] rounded-xl p-4 space-y-2">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Station & Arrangement</span>
            {station && (
              <StatusBadge
                label={station.simulation_status}
                tone={provenanceTone(station.simulation_status)}
              />
            )}
          </div>
          <div className="text-lg font-bold text-white">
            {station ? `${station.station_name} (${station.station_code})` : "Loading..."}
          </div>
          <div className="text-xs text-slate-400">
            {station ? `${station.state} · ${station.configuration_type}` : "—"}
          </div>
        </div>

        <div className="bg-[#111a2b] border border-[#253552] rounded-xl p-4 space-y-2">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Track Configuration</span>
            <StatusBadge label="Track A Target" tone="blue" />
          </div>
          <div className="text-lg font-bold text-white">
            {tracks.length} Physical Tracks (Double-Line)
          </div>
          <div className="text-xs text-slate-400">
            Track A: Maintenance eligible · Track B: Operational
          </div>
        </div>

        <div className="bg-[#111a2b] border border-[#253552] rounded-xl p-4 space-y-2">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Movements ({selectedDate})</span>
            <Train className="w-4 h-4 text-sky-400" />
          </div>
          <div className="text-lg font-bold text-white">{schedules.length} Scheduled</div>
          <div className="text-xs text-slate-400">
            Track A: {trackACount} movements · Track B: {trackBCount} movements
          </div>
        </div>

        <div className="bg-[#111a2b] border border-[#253552] rounded-xl p-4 space-y-2">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Optimization Status</span>
            {bundle && (
              <StatusBadge
                label={bundle.has_feasible_window ? "FEASIBLE" : "NO WINDOW"}
                tone={bundle.has_feasible_window ? "green" : "red"}
              />
            )}
          </div>
          <div className="text-lg font-bold text-white">
            {bundle
              ? `${bundle.recommendations.length} Top Window(s)`
              : loading
              ? "Loading..."
              : "No Requests"}
          </div>
          <div className="text-xs text-slate-400">
            {bundle
              ? `${bundle.feasible_count} feasible 15m slot(s) evaluated`
              : "Create a maintenance request to run OR-Tools"}
          </div>
        </div>
      </div>

      {/* 24-Hour Track A & B Timeline */}
      <TrackTimeline
        serviceDate={selectedDate}
        schedules={schedules}
        recommendations={bundle?.request.maintenance_date === selectedDate ? bundle.recommendations : []}
        selectedWindowStart={bundle?.request.selected_window_start}
        clearanceBefore={bundle?.request.clearance_before_minutes}
        clearanceAfter={bundle?.request.clearance_after_minutes}
      />

      {/* Bottom 2-column grid: Recommended Windows + Upcoming Maintenance Requests */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-[#111a2b] border border-[#253552] rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-white">
                Recommended Maintenance Windows
              </h3>
              <p className="text-xs text-slate-400">
                {bundle
                  ? `Request ${bundle.request.request_id} (${bundle.request.maintenance_type}, ${bundle.request.duration_minutes}m)`
                  : "No active request"}
              </p>
            </div>
            {bundle && (
              <Link
                to={`/recommendations?requestId=${bundle.request.request_id}`}
                className="text-xs text-sky-400 hover:text-sky-300 font-medium"
              >
                Inspect Details →
              </Link>
            )}
          </div>

          {bundle && bundle.has_feasible_window ? (
            <div className="space-y-3">
              {bundle.recommendations.map((rec) => (
                <div
                  key={rec.rank}
                  className="p-3.5 rounded-lg bg-[#162238] border border-emerald-500/30 flex items-start justify-between gap-4"
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                      <span className="font-semibold text-sm text-white">
                        Rank #{rec.rank}: {formatIstTime(rec.window_start)} –{" "}
                        {formatIstTime(rec.window_end)} IST
                      </span>
                    </div>
                    <p className="text-xs text-slate-300 leading-relaxed">{rec.explanation}</p>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="text-[11px] text-slate-400">Disruption</div>
                    <div className="text-base font-bold text-emerald-300">
                      {rec.disruption_score.toFixed(2)}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="p-4 rounded-lg bg-rose-500/10 border border-rose-500/30 text-xs text-rose-200 flex items-start gap-2.5">
              <ShieldAlert className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
              <div>
                {bundle?.status_message ??
                  "No feasible maintenance window found for the active request."}
              </div>
            </div>
          )}
        </div>

        <div className="bg-[#111a2b] border border-[#253552] rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-white">
                Recent & Upcoming Maintenance Requests
              </h3>
              <p className="text-xs text-slate-400">
                Click any request to view optimization results or select a window.
              </p>
            </div>
            <Link to="/history" className="text-xs text-sky-400 hover:text-sky-300 font-medium">
              View All →
            </Link>
          </div>

          <div className="space-y-2.5">
            {requests.slice(0, 5).map((req) => (
              <Link
                key={req.request_id}
                to={`/recommendations?requestId=${req.request_id}`}
                className="block p-3 rounded-lg bg-[#162238] hover:bg-[#1c2b47] border border-[#253552] transition-colors"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Clock className="w-3.5 h-3.5 text-sky-400" />
                    <span className="text-xs font-semibold text-white">{req.request_id}</span>
                    <span className="text-xs text-slate-400">
                      {req.maintenance_date} · {req.maintenance_type} ({req.duration_minutes}m)
                    </span>
                  </div>
                  <StatusBadge label={req.status} tone={requestStatusTone(req.status)} />
                </div>
                {req.selected_window_start && (
                  <div className="mt-1 text-[11px] text-emerald-300">
                    Selected: {formatIstTime(req.selected_window_start)}–
                    {formatIstTime(req.selected_window_end)} IST
                  </div>
                )}
              </Link>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

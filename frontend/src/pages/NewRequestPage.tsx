import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertCircle, Play, ShieldCheck } from "lucide-react";
import { api } from "../api/client";
import type { Station, Track } from "../types";

const MAINTENANCE_TYPES = [
  "TRACK_TAMPING",
  "OHE_INSPECTION",
  "RAIL_GRINDING",
  "POINT_MACHINE_SERVICING",
  "SIGNALLING_CABLE_TEST",
  "ULTRASONIC_RAIL_TESTING",
];

export const NewRequestPage: React.FC = () => {
  const navigate = useNavigate();
  const [stations, setStations] = useState<Station[]>([]);
  const [tracks, setTracks] = useState<Track[]>([]);

  const [stationId, setStationId] = useState("STN_YNK");
  const [trackId, setTrackId] = useState("TRK_A");
  const [maintenanceDate, setMaintenanceDate] = useState("2026-12-17");
  const [maintenanceType, setMaintenanceType] = useState("TRACK_TAMPING");
  const [durationMinutes, setDurationMinutes] = useState(120);
  const [clearanceBefore, setClearanceBefore] = useState(15);
  const [clearanceAfter, setClearanceAfter] = useState(15);
  const [allowDiversion, setAllowDiversion] = useState(false);
  const [divInfra, setDivInfra] = useState(false);
  const [divCap, setDivCap] = useState(false);
  const [divDir, setDivDir] = useState(false);
  const [divPerm, setDivPerm] = useState(false);
  const [notes, setNotes] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getStations(), api.getTracks(), api.getSettings()])
      .then(([stns, trks, settings]) => {
        setStations(stns);
        setTracks(trks);
        if (stns[0]) setStationId(stns[0].station_id);
        setClearanceBefore(settings.assumptions.clearance_buffers.default_before_minutes);
        setClearanceAfter(settings.assumptions.clearance_buffers.default_after_minutes);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load reference data"));
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const created = await api.createMaintenanceRequest({
        station_id: stationId,
        track_id: trackId,
        maintenance_date: maintenanceDate,
        maintenance_type: maintenanceType,
        duration_minutes: Number(durationMinutes),
        clearance_before_minutes: Number(clearanceBefore),
        clearance_after_minutes: Number(clearanceAfter),
        allow_diversion: allowDiversion,
        diversion_infrastructure_verified: divInfra,
        diversion_capacity_verified: divCap,
        diversion_direction_compatible: divDir,
        diversion_operating_permission: divPerm,
        notes,
      });
      await api.generateRecommendations(created.request_id);
      navigate(`/recommendations?requestId=${created.request_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit maintenance request");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">New Maintenance Block Request</h2>
        <p className="text-xs text-slate-400">
          Submit maintenance parameters and run the Google OR-Tools optimizer to evaluate feasible
          Track A windows.
        </p>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-200 text-sm flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <form
        onSubmit={handleSubmit}
        className="bg-[#111a2b] border border-[#253552] rounded-xl p-6 space-y-5"
      >
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <label className="space-y-1.5 text-xs">
            <span className="text-slate-300 font-medium">Station</span>
            <select
              value={stationId}
              onChange={(e) => setStationId(e.target.value)}
              className="w-full bg-[#090f1a] border border-[#253552] rounded-lg px-3 py-2 text-sm text-white"
            >
              {stations.map((s) => (
                <option key={s.station_id} value={s.station_id}>
                  {s.station_name} ({s.station_code})
                </option>
              ))}
            </select>
          </label>

          <label className="space-y-1.5 text-xs">
            <span className="text-slate-300 font-medium">Physical Track</span>
            <select
              value={trackId}
              onChange={(e) => setTrackId(e.target.value)}
              className="w-full bg-[#090f1a] border border-[#253552] rounded-lg px-3 py-2 text-sm text-white"
            >
              {tracks.map((t) => (
                <option key={t.track_id} value={t.track_id}>
                  {t.track_name} ({t.track_id}) —{" "}
                  {t.maintenance_eligible ? "Maintenance Target" : "Operational Only"}
                </option>
              ))}
            </select>
          </label>

          <label className="space-y-1.5 text-xs">
            <span className="text-slate-300 font-medium">Maintenance Date (IST)</span>
            <input
              type="date"
              value={maintenanceDate}
              onChange={(e) => setMaintenanceDate(e.target.value)}
              required
              className="w-full bg-[#090f1a] border border-[#253552] rounded-lg px-3 py-2 text-sm text-white"
            />
            <span className="block text-[11px] text-slate-400">
              Demo schedules available for 2026-12-17 (feasible) and 2026-12-18 (dense/infeasible for
              120m).
            </span>
          </label>

          <label className="space-y-1.5 text-xs">
            <span className="text-slate-300 font-medium">Maintenance Type</span>
            <select
              value={maintenanceType}
              onChange={(e) => setMaintenanceType(e.target.value)}
              className="w-full bg-[#090f1a] border border-[#253552] rounded-lg px-3 py-2 text-sm text-white"
            >
              {MAINTENANCE_TYPES.map((type) => (
                <option key={type} value={type}>
                  {type.replace(/_/g, " ")}
                </option>
              ))}
            </select>
          </label>

          <label className="space-y-1.5 text-xs">
            <span className="text-slate-300 font-medium">Required Maintenance Duration (minutes)</span>
            <input
              type="number"
              min={15}
              max={720}
              step={15}
              value={durationMinutes}
              onChange={(e) => setDurationMinutes(Number(e.target.value))}
              required
              className="w-full bg-[#090f1a] border border-[#253552] rounded-lg px-3 py-2 text-sm text-white"
            />
          </label>

          <div className="grid grid-cols-2 gap-3">
            <label className="space-y-1.5 text-xs">
              <span className="text-slate-300 font-medium">Clearance Before (min)</span>
              <input
                type="number"
                min={5}
                max={60}
                value={clearanceBefore}
                onChange={(e) => setClearanceBefore(Number(e.target.value))}
                required
                className="w-full bg-[#090f1a] border border-[#253552] rounded-lg px-3 py-2 text-sm text-white"
              />
            </label>
            <label className="space-y-1.5 text-xs">
              <span className="text-slate-300 font-medium">Clearance After (min)</span>
              <input
                type="number"
                min={5}
                max={60}
                value={clearanceAfter}
                onChange={(e) => setClearanceAfter(Number(e.target.value))}
                required
                className="w-full bg-[#090f1a] border border-[#253552] rounded-lg px-3 py-2 text-sm text-white"
              />
            </label>
          </div>
        </div>

        <div className="p-4 rounded-lg bg-[#0d1526] border border-[#253552] space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-semibold text-slate-200">
              <ShieldCheck className="w-4 h-4 text-amber-400" />
              <span>Track A → Track B Diversion Policy (Disabled by Default)</span>
            </div>
            <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={allowDiversion}
                onChange={(e) => setAllowDiversion(e.target.checked)}
                className="rounded border-slate-600 bg-slate-900"
              />
              <span>Evaluate Diversion</span>
            </label>
          </div>
          <p className="text-[11px] text-slate-400">
            Trains are never automatically diverted to Track B. Diversion activates only if ALL 4
            explicit verification prerequisites below are confirmed.
          </p>
          {allowDiversion && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1 text-xs text-slate-300">
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={divInfra}
                  onChange={(e) => setDivInfra(e.target.checked)}
                />
                <span>Crossover infrastructure verified</span>
              </label>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={divCap}
                  onChange={(e) => setDivCap(e.target.checked)}
                />
                <span>Track B spare capacity verified</span>
              </label>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={divDir}
                  onChange={(e) => setDivDir(e.target.checked)}
                />
                <span>Signalling direction compatible</span>
              </label>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={divPerm}
                  onChange={(e) => setDivPerm(e.target.checked)}
                />
                <span>Operating permission granted</span>
              </label>
            </div>
          )}
        </div>

        <label className="block space-y-1.5 text-xs">
          <span className="text-slate-300 font-medium">Engineering Notes</span>
          <textarea
            rows={2}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Optional scope notes (e.g., rail tamping between km 12/4 and 13/1)"
            className="w-full bg-[#090f1a] border border-[#253552] rounded-lg px-3 py-2 text-sm text-white"
          />
        </label>

        <div className="flex items-center justify-end gap-3 pt-2">
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-sky-500 hover:bg-sky-400 disabled:opacity-50 text-slate-950 font-semibold text-sm transition-colors"
          >
            <Play className="w-4 h-4" />
            {submitting ? "Running OR-Tools Optimizer..." : "Create Request & Generate Recommendations"}
          </button>
        </div>
      </form>
    </div>
  );
};

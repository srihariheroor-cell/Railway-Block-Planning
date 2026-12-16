import React, { useEffect, useState } from "react";
import { AlertTriangle, GitBranch, Lock, ShieldAlert } from "lucide-react";
import { api } from "../api/client";
import type { Station, Track } from "../types";
import { provenanceTone, StatusBadge } from "../components/StatusBadge";

export const TrackInfoPage: React.FC = () => {
  const [station, setStation] = useState<Station | null>(null);
  const [tracks, setTracks] = useState<Track[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getStations(), api.getTracks()])
      .then(([stns, trks]) => {
        setStation(stns[0] ?? null);
        setTracks(trks);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load track info"));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Physical Track & Infrastructure Configuration</h2>
        <p className="text-xs text-slate-400">
          Double-line arrangement at Yelahanka Railway Station, shared-resource restrictions, and
          explicit operating assumptions.
        </p>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-200 text-sm">
          {error}
        </div>
      )}

      {station && (
        <div className="bg-[#111a2b] border border-[#253552] rounded-xl p-5 space-y-2">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-white">
              {station.station_name} ({station.station_code})
            </h3>
            <StatusBadge
              label={station.simulation_status}
              tone={provenanceTone(station.simulation_status)}
            />
          </div>
          <p className="text-xs text-slate-300">
            {station.state} · {station.division_zone} · Arrangement:{" "}
            <strong>{station.configuration_type}</strong>
          </p>
          <p className="text-xs text-slate-400">{station.notes}</p>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {tracks.map((track) => (
          <div
            key={track.track_id}
            className={`bg-[#111a2b] rounded-xl p-5 border space-y-4 ${
              track.maintenance_eligible ? "border-sky-500/40" : "border-[#253552]"
            }`}
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <GitBranch
                  className={`w-5 h-5 ${
                    track.maintenance_eligible ? "text-sky-400" : "text-indigo-400"
                  }`}
                />
                <div>
                  <h3 className="text-base font-bold text-white">
                    {track.track_name} ({track.track_id})
                  </h3>
                  <div className="text-xs text-slate-400">
                    Arrangement: {track.arrangement} · Status: {track.operational_status}
                  </div>
                </div>
              </div>
              <StatusBadge
                label={track.simulation_status}
                tone={provenanceTone(track.simulation_status)}
              />
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="p-3 rounded-lg bg-[#0d1526] border border-[#22304a]">
                <div className="text-slate-400">Maintenance Scope</div>
                <div className="mt-1 font-semibold text-white">
                  {track.maintenance_eligible
                    ? "Eligible (Prototype Target)"
                    : "Operational Only (Excluded)"}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-[#0d1526] border border-[#22304a]">
                <div className="text-slate-400">Direction Assumption</div>
                <div className="mt-1 font-semibold text-amber-300">{track.direction_mode}</div>
              </div>
            </div>

            <div className="p-3.5 rounded-lg bg-[#0d1526] border border-[#22304a] space-y-1.5 text-xs">
              <div className="flex items-center gap-1.5 font-semibold text-amber-300">
                <AlertTriangle className="w-3.5 h-3.5" />
                <span>Shared Infrastructure Restrictions</span>
              </div>
              <p className="text-slate-300 leading-relaxed">
                {track.shared_infrastructure_restrictions}
              </p>
            </div>

            <div className="flex items-center gap-2 text-xs text-slate-400">
              <Lock className="w-3.5 h-3.5 text-slate-500" />
              <span>
                Automatic Track A → Track B diversion:{" "}
                <strong className="text-slate-200">
                  {track.diversion_allowed_default ? "Enabled" : "Disabled by default"}
                </strong>
              </span>
            </div>
          </div>
        ))}
      </div>

      <div className="bg-amber-500/10 border border-amber-500/30 rounded-xl p-4 text-xs text-amber-100/90 space-y-1.5">
        <div className="flex items-center gap-2 font-semibold text-amber-300">
          <ShieldAlert className="w-4 h-4" />
          <span>Key Infrastructure Modelling Assumptions</span>
        </div>
        <ul className="list-disc pl-5 space-y-1">
          <li>
            Platform numbers are <strong>not</strong> assumed equivalent to physical track
            identifiers (`TRK_A`, `TRK_B`).
          </li>
          <li>
            Exact cardinal directions served by Track A and Track B are not assumed without official
            station working rule verification.
          </li>
          <li>
            Track B occupancy does not invalidate Track A maintenance unless a verified shared
            crossover, junction, or interlocking conflict (`RES_CROSSOVER_NORTH`) applies.
          </li>
        </ul>
      </div>
    </div>
  );
};

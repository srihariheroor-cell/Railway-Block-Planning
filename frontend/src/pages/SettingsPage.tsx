import React, { useEffect, useState } from "react";
import { RefreshCw, Save } from "lucide-react";
import { api } from "../api/client";
import type { AssumptionsConfig, DataSource } from "../types";
import { provenanceTone, StatusBadge } from "../components/StatusBadge";

export const SettingsPage: React.FC = () => {
  const [assumptions, setAssumptions] = useState<AssumptionsConfig | null>(null);
  const [sources, setSources] = useState<DataSource[]>([]);
  const [saving, setSaving] = useState(false);
  const [recomputing, setRecomputing] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getSettings(), api.getDataSources()])
      .then(([settingsRes, srcRes]) => {
        setAssumptions(settingsRes.assumptions);
        setSources(srcRes);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load settings"));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!assumptions) return;
    setSaving(true);
    setMessage(null);
    setError(null);
    try {
      const saved = await api.updateSettings(assumptions);
      setAssumptions(saved.assumptions);
      setMessage("Settings and optimization assumptions saved to SQLite database.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save settings");
    } finally {
      setSaving(false);
    }
  };

  const handleRecomputeOccupancy = async () => {
    if (!assumptions) return;
    setRecomputing(true);
    setMessage(null);
    setError(null);
    try {
      await api.updateSettings(assumptions);
      const res = await api.recomputeOccupancy();
      setMessage(
        `Settings saved and ${res.occupancy_records_created} track occupancy records recomputed from train movements.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to recompute occupancy");
    } finally {
      setRecomputing(false);
    }
  };

  if (!assumptions) {
    return <div className="text-sm text-slate-400">Loading settings...</div>;
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h2 className="text-xl font-bold text-white">Settings & Prototype Assumptions</h2>
        <p className="text-xs text-slate-400">
          Configure prototype train priority weights, clearance buffers, stopping/passing occupancy
          models, planning horizon, and data provenance warnings.
        </p>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-200 text-sm">
          {error}
        </div>
      )}
      {message && (
        <div className="p-4 rounded-xl bg-emerald-500/15 border border-emerald-500/40 text-emerald-200 text-xs">
          {message}
        </div>
      )}

      <form onSubmit={handleSave} className="space-y-5">
        <div className="bg-[#111a2b] border border-[#253552] rounded-xl p-5 space-y-4">
          <h3 className="text-sm font-semibold text-white">
            Train Priority Weights (Prototype Assumptions, Not Official IR Rules)
          </h3>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
            {Object.entries(assumptions.priority_weights).map(([cat, weight]) => (
              <label key={cat} className="space-y-1 text-xs">
                <span className="text-slate-300">{cat}</span>
                <input
                  type="number"
                  step="0.5"
                  min={0.5}
                  max={25}
                  value={weight}
                  onChange={(e) =>
                    setAssumptions({
                      ...assumptions,
                      priority_weights: {
                        ...assumptions.priority_weights,
                        [cat]: Number(e.target.value),
                      },
                    })
                  }
                  className="w-full bg-[#090f1a] border border-[#253552] rounded-lg px-3 py-2 text-sm text-white"
                />
              </label>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          <div className="bg-[#111a2b] border border-[#253552] rounded-xl p-5 space-y-4">
            <h3 className="text-sm font-semibold text-white">Clearance Buffers & Horizon</h3>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <label className="space-y-1">
                <span className="text-slate-300">Default Before (min)</span>
                <input
                  type="number"
                  min={0}
                  max={60}
                  value={assumptions.clearance_buffers.default_before_minutes}
                  onChange={(e) =>
                    setAssumptions({
                      ...assumptions,
                      clearance_buffers: {
                        ...assumptions.clearance_buffers,
                        default_before_minutes: Number(e.target.value),
                      },
                    })
                  }
                  className="w-full bg-[#090f1a] border border-[#253552] rounded-lg px-3 py-2 text-sm text-white"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-300">Default After (min)</span>
                <input
                  type="number"
                  min={0}
                  max={60}
                  value={assumptions.clearance_buffers.default_after_minutes}
                  onChange={(e) =>
                    setAssumptions({
                      ...assumptions,
                      clearance_buffers: {
                        ...assumptions.clearance_buffers,
                        default_after_minutes: Number(e.target.value),
                      },
                    })
                  }
                  className="w-full bg-[#090f1a] border border-[#253552] rounded-lg px-3 py-2 text-sm text-white"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-300">Candidate Interval (min)</span>
                <select
                  value={assumptions.planning_horizon.candidate_interval_minutes}
                  onChange={(e) =>
                    setAssumptions({
                      ...assumptions,
                      planning_horizon: {
                        ...assumptions.planning_horizon,
                        candidate_interval_minutes: Number(e.target.value),
                      },
                    })
                  }
                  className="w-full bg-[#090f1a] border border-[#253552] rounded-lg px-3 py-2 text-sm text-white"
                >
                  <option value={15}>15 minutes</option>
                  <option value={30}>30 minutes</option>
                  <option value={5}>5 minutes</option>
                </select>
              </label>
              <label className="space-y-1">
                <span className="text-slate-300">Horizon (IST)</span>
                <input
                  type="text"
                  disabled
                  value={`${assumptions.planning_horizon.start_time} – ${assumptions.planning_horizon.end_time}`}
                  className="w-full bg-[#090f1a]/60 border border-[#253552] rounded-lg px-3 py-2 text-sm text-slate-400"
                />
              </label>
            </div>
          </div>

          <div className="bg-[#111a2b] border border-[#253552] rounded-xl p-5 space-y-4">
            <h3 className="text-sm font-semibold text-white">
              Occupancy Estimation Models (Stopping vs. Passing)
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
              <label className="space-y-1">
                <span className="text-slate-300">Stopping Approach (m)</span>
                <input
                  type="number"
                  min={1}
                  max={30}
                  value={assumptions.occupancy_estimation.stopping_approach_margin_minutes}
                  onChange={(e) =>
                    setAssumptions({
                      ...assumptions,
                      occupancy_estimation: {
                        ...assumptions.occupancy_estimation,
                        stopping_approach_margin_minutes: Number(e.target.value),
                      },
                    })
                  }
                  className="w-full bg-[#090f1a] border border-[#253552] rounded-lg px-3 py-2 text-sm text-white"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-300">Stopping Departure (m)</span>
                <input
                  type="number"
                  min={1}
                  max={30}
                  value={assumptions.occupancy_estimation.stopping_departure_margin_minutes}
                  onChange={(e) =>
                    setAssumptions({
                      ...assumptions,
                      occupancy_estimation: {
                        ...assumptions.occupancy_estimation,
                        stopping_departure_margin_minutes: Number(e.target.value),
                      },
                    })
                  }
                  className="w-full bg-[#090f1a] border border-[#253552] rounded-lg px-3 py-2 text-sm text-white"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-300">Passing Duration (m)</span>
                <input
                  type="number"
                  min={1}
                  max={30}
                  value={assumptions.occupancy_estimation.passing_passage_duration_minutes}
                  onChange={(e) =>
                    setAssumptions({
                      ...assumptions,
                      occupancy_estimation: {
                        ...assumptions.occupancy_estimation,
                        passing_passage_duration_minutes: Number(e.target.value),
                      },
                    })
                  }
                  className="w-full bg-[#090f1a] border border-[#253552] rounded-lg px-3 py-2 text-sm text-white"
                />
              </label>
            </div>
            <label className="flex items-center gap-2 text-xs text-slate-300 pt-1">
              <input
                type="checkbox"
                checked={assumptions.provenance_policy.reject_on_missing_occupancy}
                onChange={(e) =>
                  setAssumptions({
                    ...assumptions,
                    provenance_policy: {
                      ...assumptions.provenance_policy,
                      reject_on_missing_occupancy: e.target.checked,
                    },
                  })
                }
              />
              <span>Strictly reject windows when occupancy coverage is missing/incomplete</span>
            </label>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-end gap-3">
          <button
            type="button"
            disabled={recomputing}
            onClick={handleRecomputeOccupancy}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-600 text-xs font-medium text-white disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${recomputing ? "animate-spin" : ""}`} />
            Save & Recompute Track Occupancies
          </button>
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-5 py-2 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 text-xs font-semibold disabled:opacity-50"
          >
            <Save className="w-3.5 h-3.5" />
            {saving ? "Saving..." : "Save Settings"}
          </button>
        </div>
      </form>

      {/* Data Provenance Catalog */}
      <div className="bg-[#111a2b] border border-[#253552] rounded-xl p-5 space-y-3">
        <h3 className="text-sm font-semibold text-white">Data Provenance Configuration</h3>
        <div className="space-y-2">
          {sources.map((src) => (
            <div
              key={src.source_id}
              className="p-3 rounded-lg bg-[#0d1526] border border-[#22304a] flex flex-wrap items-start justify-between gap-2 text-xs"
            >
              <div className="space-y-0.5">
                <div className="font-semibold text-white">
                  {src.source_name} ({src.source_id})
                </div>
                <div className="text-slate-300">{src.description}</div>
                <div className="text-slate-400">{src.reliability_notes}</div>
              </div>
              <StatusBadge label={src.classification} tone={provenanceTone(src.classification)} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

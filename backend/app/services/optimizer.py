"""Google OR-Tools CP-SAT optimization engine for railway maintenance block planning."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, List, Optional, Tuple

from ortools.sat.python import cp_model

from app.services.occupancy import IST_TZ, parse_ist_datetime


@dataclass(frozen=True)
class DiversionPolicy:
    allow_diversion: bool = False
    infrastructure_verified: bool = False
    capacity_verified: bool = False
    direction_compatible: bool = False
    operating_permission: bool = False

    def is_explicitly_permitted(self) -> bool:
        return (
            self.allow_diversion
            and self.infrastructure_verified
            and self.capacity_verified
            and self.direction_compatible
            and self.operating_permission
        )


@dataclass
class OptimizationInput:
    station_id: str
    track_id: str
    maintenance_date: str
    duration_minutes: int
    clearance_before_minutes: int
    clearance_after_minutes: int
    movements: List[Dict[str, Any]]
    assignments_by_movement: Dict[str, str]
    occupancies: List[Dict[str, Any]]
    assumptions: Dict[str, Any]
    diversion_policy: DiversionPolicy = field(default_factory=DiversionPolicy)
    missing_occupancy_movements: List[str] = field(default_factory=list)
    maintenance_eligible_tracks: Optional[List[str]] = None


@dataclass
class CandidateEvaluation:
    start_minute: int
    end_minute: int
    feasible: bool
    disruption_score: float
    reason_code: str
    explanation: str
    conflicting_occupancy_ids: List[str] = field(default_factory=list)
    conflicting_trains: List[str] = field(default_factory=list)
    relevant_movements: List[Dict[str, Any]] = field(default_factory=list)
    score_breakdown: Dict[str, Any] = field(default_factory=dict)


@dataclass
class OptimizationResult:
    has_feasible_window: bool
    feasible_count: int
    status_message: str
    recommendations: List[Dict[str, Any]]
    rejected_windows: List[Dict[str, Any]]
    data_provenance_warnings: List[str]


def _day_bounds(maintenance_date: str) -> Tuple[datetime, datetime]:
    target = date.fromisoformat(maintenance_date)
    day_start = datetime.combine(target, time(0, 0), tzinfo=IST_TZ)
    day_end = day_start + timedelta(days=1)
    return day_start, day_end


def _minute_to_iso(day_start: datetime, minute: int) -> str:
    return (day_start + timedelta(minutes=minute)).isoformat()


def _minute_to_hhmm(minute: int) -> str:
    h, m = divmod(minute, 60)
    return f"{h:02d}:{m:02d}"


def _intervals_overlap(a_start: float, a_end: float, b_start: float, b_end: float) -> bool:
    return a_start < b_end and a_end > b_start


def _validate_records(opt_input: OptimizationInput) -> None:
    seen_trains: set[str] = set()
    # Allow multiple movements per train across dates, but disallow duplicate movement_ids
    seen_movements: set[str] = set()
    for mov in opt_input.movements:
        mid = str(mov.get("movement_id", "")).strip()
        tid = str(mov.get("train_id", "")).strip()
        if not mid or not tid:
            raise ValueError("Movement record missing movement_id or train_id")
        if mid in seen_movements:
            raise ValueError(f"Duplicate movement_id detected: {mid}")
        seen_movements.add(mid)
        seen_trains.add(tid)

        entry_raw = mov.get("scheduled_entry_time")
        exit_raw = mov.get("scheduled_exit_time")
        if entry_raw and exit_raw:
            entry_dt = parse_ist_datetime(str(entry_raw))
            exit_dt = parse_ist_datetime(str(exit_raw))
            if exit_dt <= entry_dt:
                raise ValueError(f"Invalid movement times for {mid}: exit <= entry")

    seen_occ: set[str] = set()
    for occ in opt_input.occupancies:
        oid = str(occ.get("occupancy_id", "")).strip()
        if not oid:
            raise ValueError("Occupancy record missing occupancy_id")
        if oid in seen_occ:
            raise ValueError(f"Duplicate occupancy_id detected: {oid}")
        seen_occ.add(oid)
        o_start = parse_ist_datetime(str(occ["occupancy_start"]))
        o_end = parse_ist_datetime(str(occ["occupancy_end"]))
        if o_end <= o_start:
            raise ValueError(f"Invalid occupancy interval for {oid}: end <= start")


def _can_divert_movement(
    occ_start_min: float,
    occ_end_min: float,
    track_b_intervals: List[Tuple[float, float]],
    policy: DiversionPolicy,
    shared_resource_id: str,
) -> bool:
    if not policy.is_explicitly_permitted():
        return False
    # Shared crossover/junction movements cannot simply bypass shared throat infrastructure.
    if shared_resource_id:
        return False
    for b_start, b_end in track_b_intervals:
        if _intervals_overlap(occ_start_min, occ_end_min, b_start, b_end):
            return False
    return True


def _compute_disruption_score(
    start_min: int,
    end_min: int,
    buf_before: int,
    buf_after: int,
    projected_occupancies: List[Dict[str, Any]],
    diverted_events: List[Dict[str, Any]],
    assumptions: Dict[str, Any],
    day_start: datetime,
) -> Tuple[float, List[Dict[str, Any]], Dict[str, Any]]:
    penalties_cfg = assumptions["operational_penalties"]
    prox_window = float(penalties_cfg.get("proximity_window_minutes", 60))
    prox_factor = float(penalties_cfg.get("proximity_penalty_per_priority", 1.5))
    peak_hours = set(int(h) for h in penalties_cfg.get("daytime_peak_hours", [7, 8, 9, 10, 17, 18, 19, 20]))
    peak_penalty = float(penalties_cfg.get("daytime_peak_penalty", 25.0))
    shared_near_penalty = float(penalties_cfg.get("shared_resource_near_penalty", 12.0))
    midnight_penalty = float(penalties_cfg.get("midnight_boundary_penalty", 5.0))

    train_impact_total = 0.0
    shared_near_total = 0.0
    diversion_total = 0.0
    relevant_movements: List[Dict[str, Any]] = []
    movement_components: List[Dict[str, Any]] = []

    for item in projected_occupancies:
        o_start = item["rel_start"]
        o_end = item["rel_end"]

        # Gap between protected block boundary and occupancy interval
        if o_end <= start_min:
            raw_gap = start_min - o_end
            req_buf = buf_before
        elif o_start >= end_min:
            raw_gap = o_start - end_min
            req_buf = buf_after
        else:
            raw_gap = 0.0
            req_buf = 0

        if item["affects_target_track"]:
            max_threshold = req_buf + prox_window
            if raw_gap < max_threshold:
                impact_ratio = max(0.0, (max_threshold - raw_gap) / prox_window)
                contribution = round(item["priority_weight"] * impact_ratio * prox_factor, 2)
                train_impact_total += contribution
                movement_components.append(
                    {
                        "movement_id": item["movement_id"],
                        "train_number": item["train_number"],
                        "priority_weight": item["priority_weight"],
                        "impact_factor": round(impact_ratio, 3),
                        "gap_minutes": round(raw_gap, 1),
                        "score_contribution": contribution,
                    }
                )
            relevant_movements.append(
                {
                    "movement_id": item["movement_id"],
                    "train_id": item["train_id"],
                    "train_number": item["train_number"],
                    "train_name": item["train_name"],
                    "train_category": item["train_category"],
                    "priority_weight": item["priority_weight"],
                    "track_id": item["track_id"],
                    "occupancy_start": item["occupancy_start"],
                    "occupancy_end": item["occupancy_end"],
                    "occupancy_type": item["occupancy_type"],
                    "shared_resource_id": item["shared_resource_id"],
                    "gap_minutes": round(raw_gap, 1),
                    "simulation_status": item["simulation_status"],
                }
            )
            if item["shared_resource_id"] and raw_gap <= prox_window + req_buf:
                shared_near_total += shared_near_penalty

    for div_item in diverted_events:
        div_cost = round(div_item["priority_weight"] * 4.0 + 20.0, 2)
        diversion_total += div_cost

    # Daytime peak hour check: if any occupied hour overlaps peak_hours
    window_hours = set(range(start_min // 60, min(23, (end_min - 1) // 60) + 1))
    peak_overlap = bool(window_hours & peak_hours)
    peak_cost = peak_penalty if peak_overlap else 0.0

    # Midnight boundary check
    midnight_cost = midnight_penalty if (start_min == 0 or end_min == 1440) else 0.0

    total_score = round(
        train_impact_total + peak_cost + shared_near_total + midnight_cost + diversion_total,
        2,
    )

    # Sort relevant movements by smallest gap first
    relevant_movements.sort(key=lambda m: (m["gap_minutes"], m["occupancy_start"]))

    breakdown = {
        "train_priority_impact_score": round(train_impact_total, 2),
        "daytime_peak_penalty": round(peak_cost, 2),
        "shared_resource_proximity_penalty": round(shared_near_total, 2),
        "midnight_boundary_penalty": round(midnight_cost, 2),
        "diversion_penalty": round(diversion_total, 2),
        "diverted_movements": [d["movement_id"] for d in diverted_events],
        "movement_components": movement_components,
        "window_label": f"{_minute_to_hhmm(start_min)}–{_minute_to_hhmm(end_min)} IST",
        "window_start_iso": _minute_to_iso(day_start, start_min),
        "window_end_iso": _minute_to_iso(day_start, end_min),
    }
    return total_score, relevant_movements[:6], breakdown


def optimize_maintenance_windows(opt_input: OptimizationInput) -> OptimizationResult:
    """
    Find up to the best 3 feasible maintenance windows using Google OR-Tools CP-SAT.

    Hard constraints:
    - Target maintenance track eligibility (Track A only unless configured)
    - Essential occupancy completeness (missing occupancy is never assumed empty)
    - No overlap with target track occupancy + clearance buffers
    - Verified shared-resource conflicts (crossovers/junctions)
    - Track B occupancy does NOT block Track A unless shared-resource conflict exists
    - Diversion prohibited unless all explicit verification flags are True
    - Midnight and planning horizon boundaries respected
    """
    _validate_records(opt_input)

    eligible_tracks = opt_input.maintenance_eligible_tracks or ["TRK_A"]
    assumptions = opt_input.assumptions
    horizon_cfg = assumptions["planning_horizon"]
    horizon_start = int(horizon_cfg.get("start_minute", 0))
    horizon_end = int(horizon_cfg.get("end_minute", 1440))
    interval_min = int(horizon_cfg.get("candidate_interval_minutes", 15))
    day_start, day_end = _day_bounds(opt_input.maintenance_date)

    warnings: List[str] = []
    warn_classes = set(
        assumptions.get("provenance_policy", {}).get(
            "warn_on_classifications", ["SIMULATED", "ESTIMATED", "UNVERIFIED"]
        )
    )
    seen_statuses = {
        str(o.get("simulation_status", "")) for o in opt_input.occupancies
    } | {str(m.get("simulation_status", "")) for m in opt_input.movements}
    flagged = sorted(seen_statuses & warn_classes)
    if flagged:
        warnings.append(
            f"Recommendations rely on {', '.join(flagged)} demonstration data, not verified live Indian Railways telemetry."
        )
    warnings.append(
        "Decision-support output only: final maintenance block authorization remains with authorized railway officials."
    )

    if opt_input.track_id not in eligible_tracks:
        return OptimizationResult(
            has_feasible_window=False,
            feasible_count=0,
            status_message=(
                f"Maintenance planning is restricted to eligible tracks ({', '.join(eligible_tracks)}). "
                f"Track {opt_input.track_id} remains operational."
            ),
            recommendations=[],
            rejected_windows=[
                {
                    "window_start": _minute_to_iso(day_start, horizon_start),
                    "window_end": _minute_to_iso(day_start, horizon_end),
                    "reason_code": "TRACK_NOT_ELIGIBLE",
                    "explanation": f"Track {opt_input.track_id} is not eligible for maintenance in the prototype scope.",
                    "conflicting_occupancy_ids": [],
                    "conflicting_trains": [],
                }
            ],
            data_provenance_warnings=warnings,
        )

    if opt_input.missing_occupancy_movements:
        warnings.append(
            f"Incomplete occupancy coverage for movements: {', '.join(opt_input.missing_occupancy_movements)}."
        )
        if assumptions.get("provenance_policy", {}).get("reject_on_missing_occupancy", True):
            return OptimizationResult(
                has_feasible_window=False,
                feasible_count=0,
                status_message=(
                    "No feasible window established: essential track occupancy data is missing for "
                    f"movement(s) {', '.join(opt_input.missing_occupancy_movements)}. "
                    "Missing occupancy is never assumed to be an empty track."
                ),
                recommendations=[],
                rejected_windows=[
                    {
                        "window_start": _minute_to_iso(day_start, horizon_start),
                        "window_end": _minute_to_iso(day_start, horizon_end),
                        "reason_code": "MISSING_OCCUPANCY_DATA",
                        "explanation": (
                            "Essential occupancy data is missing for "
                            f"{', '.join(opt_input.missing_occupancy_movements)}; feasibility cannot be verified."
                        ),
                        "conflicting_occupancy_ids": [],
                        "conflicting_trains": opt_input.missing_occupancy_movements,
                    }
                ],
                data_provenance_warnings=warnings,
            )

    duration = opt_input.duration_minutes
    if duration <= 0 or duration > (horizon_end - horizon_start):
        return OptimizationResult(
            has_feasible_window=False,
            feasible_count=0,
            status_message=f"Requested duration ({duration} min) exceeds planning horizon.",
            recommendations=[],
            rejected_windows=[],
            data_provenance_warnings=warnings,
        )

    if opt_input.diversion_policy.allow_diversion and not opt_input.diversion_policy.is_explicitly_permitted():
        warnings.append(
            "Diversion was requested, but one or more required verifications "
            "(infrastructure, capacity, direction compatibility, operating permission) are False; diversion remains DISABLED."
        )

    movements_by_id: Dict[str, Dict[str, Any]] = {
        str(m["movement_id"]): m for m in opt_input.movements
    }
    priority_weights = assumptions.get("priority_weights", {})

    # Project all relevant occupancies onto the maintenance_date timeline in minutes [day_start = 0].
    projected: List[Dict[str, Any]] = []
    track_b_intervals: List[Tuple[float, float]] = []

    buf_before = opt_input.clearance_before_minutes
    buf_after = opt_input.clearance_after_minutes
    search_lo = day_start - timedelta(minutes=buf_after)
    search_hi = day_end + timedelta(minutes=buf_before)

    for occ in opt_input.occupancies:
        o_start_dt = parse_ist_datetime(str(occ["occupancy_start"]))
        o_end_dt = parse_ist_datetime(str(occ["occupancy_end"]))
        if o_end_dt <= search_lo or o_start_dt >= search_hi:
            continue

        rel_start = (o_start_dt - day_start).total_seconds() / 60.0
        rel_end = (o_end_dt - day_start).total_seconds() / 60.0

        mid = str(occ["movement_id"])
        mov = movements_by_id.get(mid, {})
        cat = str(mov.get("train_category", "EXPRESS"))
        p_weight = float(mov.get("priority_weight", priority_weights.get(cat, 5.0)))
        occ_track = str(occ["track_id"])
        occ_type = str(occ.get("occupancy_type", ""))
        shared_res = str(occ.get("shared_resource_id", "") or "")

        # Track B occupancy does NOT affect Track A unless it is a SHARED_CROSSOVER on Track A.
        affects_target = occ_track == opt_input.track_id or occ_type == "SHARED_CROSSOVER"

        if occ_track != opt_input.track_id and occ_type != "SHARED_CROSSOVER":
            track_b_intervals.append((rel_start, rel_end))

        projected.append(
            {
                "occupancy_id": str(occ["occupancy_id"]),
                "movement_id": mid,
                "train_id": str(occ["train_id"]),
                "train_number": str(mov.get("train_number", occ["train_id"])),
                "train_name": str(mov.get("train_name", occ["train_id"])),
                "train_category": cat,
                "priority_weight": p_weight,
                "track_id": occ_track,
                "occupancy_start": str(occ["occupancy_start"]),
                "occupancy_end": str(occ["occupancy_end"]),
                "occupancy_type": occ_type,
                "shared_resource_id": shared_res,
                "simulation_status": str(occ.get("simulation_status", "SIMULATED")),
                "rel_start": rel_start,
                "rel_end": rel_end,
                "affects_target_track": affects_target,
            }
        )

    # Evaluate every candidate start slot on the configured interval grid
    candidate_starts = list(range(horizon_start, horizon_end - duration + 1, interval_min))
    evaluations: List[CandidateEvaluation] = []

    for s in candidate_starts:
        e = s + duration
        prot_start = s - buf_before
        prot_end = e + buf_after

        hard_conflicts: List[Dict[str, Any]] = []
        diverted_events: List[Dict[str, Any]] = []
        shared_conflict = False
        buffer_only_conflict = False

        for item in projected:
            if not item["affects_target_track"]:
                continue
            o_s = item["rel_start"]
            o_e = item["rel_end"]

            if _intervals_overlap(prot_start, prot_end, o_s, o_e):
                # Check if diversion is explicitly permitted and possible onto Track B
                if item["occupancy_type"] != "SHARED_CROSSOVER" and _can_divert_movement(
                    o_s, o_e, track_b_intervals, opt_input.diversion_policy, item["shared_resource_id"]
                ):
                    diverted_events.append(item)
                    continue

                hard_conflicts.append(item)
                if item["occupancy_type"] == "SHARED_CROSSOVER" or item["shared_resource_id"]:
                    shared_conflict = True
                elif not _intervals_overlap(s, e, o_s, o_e):
                    buffer_only_conflict = True

        if hard_conflicts:
            if shared_conflict:
                reason_code = "SHARED_RESOURCE_CONFLICT"
            elif buffer_only_conflict:
                reason_code = "CLEARANCE_BUFFER_CONFLICT"
            else:
                reason_code = "TRACK_OCCUPANCY_CONFLICT"

            train_labels = sorted({f"{c['train_number']} ({c['movement_id']})" for c in hard_conflicts})
            occ_ids = [c["occupancy_id"] for c in hard_conflicts]
            explanation = (
                f"Rejected {_minute_to_hhmm(s)}–{_minute_to_hhmm(e)} IST due to {reason_code.lower().replace('_', ' ')} "
                f"with {', '.join(train_labels)} (including {buf_before}m pre / {buf_after}m post clearance buffers)."
            )
            evaluations.append(
                CandidateEvaluation(
                    start_minute=s,
                    end_minute=e,
                    feasible=False,
                    disruption_score=float("inf"),
                    reason_code=reason_code,
                    explanation=explanation,
                    conflicting_occupancy_ids=occ_ids,
                    conflicting_trains=train_labels,
                )
            )
        else:
            score, rel_movs, breakdown = _compute_disruption_score(
                s,
                e,
                buf_before,
                buf_after,
                projected,
                diverted_events,
                assumptions,
                day_start,
            )
            div_note = ""
            if diverted_events:
                div_ids = ", ".join(d["train_number"] for d in diverted_events)
                div_note = f" Authorized diversion modeled for {div_ids} onto Track B (verified capacity/permission)."
            explanation = (
                f"Feasible {duration}-min window {_minute_to_hhmm(s)}–{_minute_to_hhmm(e)} IST "
                f"with {buf_before}m pre and {buf_after}m post clearance buffers free of Track A and shared-resource conflicts. "
                f"Disruption score: {score:.2f} (train proximity impact {breakdown['train_priority_impact_score']:.2f}, "
                f"peak penalty {breakdown['daytime_peak_penalty']:.2f}, shared proximity {breakdown['shared_resource_proximity_penalty']:.2f}).{div_note}"
            )
            evaluations.append(
                CandidateEvaluation(
                    start_minute=s,
                    end_minute=e,
                    feasible=True,
                    disruption_score=score,
                    reason_code="FEASIBLE",
                    explanation=explanation,
                    relevant_movements=rel_movs,
                    score_breakdown=breakdown,
                )
            )

    feasible_evals = [ev for ev in evaluations if ev.feasible]
    rejected_evals = [ev for ev in evaluations if not ev.feasible]

    # Use Google OR-Tools CP-SAT to select up to 3 optimal feasible windows.
    selected_indices: List[int] = []

    def solve_cpsat(require_non_overlapping: bool) -> Optional[int]:
        model = cp_model.CpModel()
        x = [model.NewBoolVar(f"slot_{idx}") for idx in range(len(evaluations))]

        for idx, ev in enumerate(evaluations):
            if not ev.feasible or idx in selected_indices:
                model.Add(x[idx] == 0)
            elif require_non_overlapping:
                for chosen_idx in selected_indices:
                    chosen_ev = evaluations[chosen_idx]
                    if _intervals_overlap(
                        ev.start_minute, ev.end_minute, chosen_ev.start_minute, chosen_ev.end_minute
                    ):
                        model.Add(x[idx] == 0)
                        break

        model.Add(sum(x) == 1)
        # Scale score to integer hundredths for CP-SAT linear objective
        model.Minimize(
            sum(int(round(ev.disruption_score * 100)) * x[idx] for idx, ev in enumerate(evaluations) if ev.feasible)
        )

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 5.0
        status = solver.Solve(model)
        if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            for idx in range(len(evaluations)):
                if solver.Value(x[idx]) == 1:
                    return idx
        return None

    # Pass 1: Prefer distinct non-overlapping windows across the day (up to 3)
    while len(selected_indices) < 3:
        picked = solve_cpsat(require_non_overlapping=True)
        if picked is None:
            break
        selected_indices.append(picked)

    # Pass 2: If fewer than 3 non-overlapping windows exist, fill up to 3 from remaining feasible slots
    while len(selected_indices) < 3:
        picked = solve_cpsat(require_non_overlapping=False)
        if picked is None:
            break
        selected_indices.append(picked)

    # Ensure final recommendations are strictly ordered by disruption score ascending
    selected_indices.sort(key=lambda idx: (evaluations[idx].disruption_score, evaluations[idx].start_minute))

    recommendations: List[Dict[str, Any]] = []
    for rank, idx in enumerate(selected_indices, start=1):
        ev = evaluations[idx]
        recommendations.append(
            {
                "rank": rank,
                "window_start": _minute_to_iso(day_start, ev.start_minute),
                "window_end": _minute_to_iso(day_start, ev.end_minute),
                "duration_minutes": duration,
                "disruption_score": ev.disruption_score,
                "feasibility_status": "FEASIBLE",
                "explanation": ev.explanation,
                "relevant_movements": ev.relevant_movements,
                "score_breakdown": ev.score_breakdown,
                "provenance_warning": warnings[0] if warnings else "",
            }
        )

    # Summarize representative rejected windows (grouped/sampled across conflict types so UI is readable)
    rejected_samples: List[Dict[str, Any]] = []
    seen_buckets: set[Tuple[str, Tuple[str, ...]]] = set()
    for ev in rejected_evals:
        bucket = (ev.reason_code, tuple(ev.conflicting_trains))
        if bucket not in seen_buckets or len(rejected_samples) < 8:
            seen_buckets.add(bucket)
            rejected_samples.append(
                {
                    "window_start": _minute_to_iso(day_start, ev.start_minute),
                    "window_end": _minute_to_iso(day_start, ev.end_minute),
                    "reason_code": ev.reason_code,
                    "explanation": ev.explanation,
                    "conflicting_occupancy_ids": ev.conflicting_occupancy_ids,
                    "conflicting_trains": ev.conflicting_trains,
                }
            )
        if len(rejected_samples) >= 24:
            break

    has_feasible = len(recommendations) > 0
    if not has_feasible:
        status_message = (
            f"No feasible {duration}-minute maintenance window found on {opt_input.track_id} "
            f"for {opt_input.maintenance_date}. Every candidate 15-minute slot conflicts with "
            f"scheduled Track A occupancy, clearance buffers ({buf_before}m/{buf_after}m), or shared resources."
        )
    elif len(recommendations) < 3:
        status_message = (
            f"Found {len(recommendations)} feasible window option(s) (fewer than 3 available) "
            f"on {opt_input.track_id} for {opt_input.maintenance_date}."
        )
    else:
        status_message = (
            f"Recommended top 3 feasible maintenance windows on {opt_input.track_id} "
            f"for {opt_input.maintenance_date} (from {len(feasible_evals)} feasible candidate slots)."
        )

    return OptimizationResult(
        has_feasible_window=has_feasible,
        feasible_count=len(feasible_evals),
        status_message=status_message,
        recommendations=recommendations,
        rejected_windows=rejected_samples,
        data_provenance_warnings=warnings,
    )

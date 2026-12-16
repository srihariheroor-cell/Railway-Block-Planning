"""Configurable track occupancy estimation module for stopping and passing trains."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Iterable, List, Optional, Tuple

IST_TZ = timezone(timedelta(hours=5, minutes=30))


@dataclass(frozen=True)
class EstimatedOccupancyRecord:
    occupancy_id: str
    movement_id: str
    train_id: str
    track_id: str
    occupancy_start: str
    occupancy_end: str
    occupancy_type: str
    shared_resource_id: str
    data_source: str
    simulation_status: str
    assumption_id: str


def parse_ist_datetime(value: str) -> datetime:
    """Parse ISO-8601 timestamp and normalize to IST (+05:30)."""
    dt = datetime.fromisoformat(value.strip())
    if dt.tzinfo is None:
        return dt.replace(tzinfo=IST_TZ)
    return dt.astimezone(IST_TZ)


def estimate_occupancy_for_movement(
    movement_id: str,
    train_id: str,
    track_id: str,
    movement_type: str,
    scheduled_entry_time: Optional[str],
    scheduled_exit_time: Optional[str],
    assumptions: Dict[str, Any],
    shared_resource_id: str = "",
    target_maintenance_track_id: str = "TRK_A",
) -> Tuple[List[EstimatedOccupancyRecord], Optional[str]]:
    """
    Estimate track occupancy using distinct models for stopping vs passing trains.

    - STOPPING trains use scheduled arrival/departure plus configurable approach & departure margins.
    - PASSING trains use a separate configurable passage-duration model (never stopping margins).
    - Missing entry/exit timestamps return an error reason and never fabricate an empty track.
    """
    if not scheduled_entry_time or not scheduled_exit_time:
        return [], f"Movement {movement_id} has incomplete schedule timestamps"

    try:
        entry_dt = parse_ist_datetime(scheduled_entry_time)
        exit_dt = parse_ist_datetime(scheduled_exit_time)
    except ValueError as exc:
        return [], f"Movement {movement_id} has invalid timestamps: {exc}"

    if exit_dt <= entry_dt:
        return [], f"Movement {movement_id} has exit time <= entry time"

    occ_cfg = assumptions["occupancy_estimation"]
    m_type = movement_type.strip().upper()
    records: List[EstimatedOccupancyRecord] = []

    if m_type == "STOPPING":
        approach_min = int(occ_cfg["stopping_approach_margin_minutes"])
        departure_min = int(occ_cfg["stopping_departure_margin_minutes"])
        occ_start = entry_dt - timedelta(minutes=approach_min)
        occ_end = exit_dt + timedelta(minutes=departure_min)
        occ_type = "STOPPING_MODEL"
        assumption_id = str(occ_cfg.get("stopping_assumption_id", "ASM_STOP_STD_V1"))
    elif m_type == "PASSING":
        # Separate passage-duration model: strictly independent of stopping margins.
        passage_min = int(occ_cfg["passing_passage_duration_minutes"])
        if passage_min <= 0:
            return [], f"Passing passage duration must be positive (got {passage_min})"
        occ_start = entry_dt
        occ_end = entry_dt + timedelta(minutes=passage_min)
        occ_type = "PASSING_MODEL"
        assumption_id = str(occ_cfg.get("passing_assumption_id", "ASM_PASS_STD_V1"))
    else:
        return [], f"Movement {movement_id} has unsupported movement_type {movement_type!r}"

    records.append(
        EstimatedOccupancyRecord(
            occupancy_id=f"OCC_EST_{movement_id}",
            movement_id=movement_id,
            train_id=train_id,
            track_id=track_id,
            occupancy_start=occ_start.isoformat(),
            occupancy_end=occ_end.isoformat(),
            occupancy_type=occ_type,
            shared_resource_id=shared_resource_id,
            data_source="SRC_EST_OCC_MODEL",
            simulation_status="ESTIMATED",
            assumption_id=assumption_id,
        )
    )

    if shared_resource_id and track_id != target_maintenance_track_id:
        pre_margin = int(occ_cfg.get("shared_resource_pre_margin_minutes", 5))
        shared_start = occ_start - timedelta(minutes=pre_margin)
        records.append(
            EstimatedOccupancyRecord(
                occupancy_id=f"OCC_SHR_{movement_id}",
                movement_id=movement_id,
                train_id=train_id,
                track_id=target_maintenance_track_id,
                occupancy_start=shared_start.isoformat(),
                occupancy_end=occ_end.isoformat(),
                occupancy_type="SHARED_CROSSOVER",
                shared_resource_id=shared_resource_id,
                data_source="SRC_SYN_PROTO",
                simulation_status="SIMULATED",
                assumption_id=str(
                    occ_cfg.get("shared_resource_assumption_id", "ASM_SHARED_RES_V1")
                ),
            )
        )

    return records, None


def find_missing_occupancy_movements(
    movements: Iterable[Dict[str, Any]],
    assignments_by_movement: Dict[str, str],
    occupancies: Iterable[Dict[str, Any]],
    target_track_id: str,
    target_date: str,
) -> List[str]:
    """
    Identify movements on target_track_id (or using shared resources) for target_date
    that lack valid occupancy intervals. Missing occupancy must never be treated as free track.
    """
    occ_by_movement: Dict[str, List[Dict[str, Any]]] = {}
    for occ in occupancies:
        occ_by_movement.setdefault(str(occ["movement_id"]), []).append(occ)

    missing: List[str] = []
    for mov in movements:
        mid = str(mov["movement_id"])
        assigned_track = assignments_by_movement.get(mid, "")
        shared_res = str(mov.get("shared_resource_id", "") or "")
        service_date = str(mov.get("service_date", ""))

        # Check movements on target date (or adjacent date if entry/exit touches target date)
        touches_date = service_date == target_date
        if not touches_date:
            entry_str = str(mov.get("scheduled_entry_time", "") or "")
            exit_str = str(mov.get("scheduled_exit_time", "") or "")
            if entry_str.startswith(target_date) or exit_str.startswith(target_date):
                touches_date = True

        if not touches_date:
            continue

        if assigned_track == target_track_id or bool(shared_res):
            mov_occs = occ_by_movement.get(mid, [])
            valid_for_target = [
                o
                for o in mov_occs
                if o.get("track_id") == target_track_id
                and o.get("occupancy_start")
                and o.get("occupancy_end")
            ]
            if not valid_for_target:
                missing.append(mid)

    return missing

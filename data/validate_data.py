"""Standalone data validation script for Railway-Block-Planning CSV and JSON datasets."""

from __future__ import annotations

import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Set

VALID_PROVENANCE: Set[str] = {
    "VERIFIED_OFFICIAL",
    "PUBLIC_REFERENCE",
    "SIMULATED",
    "ESTIMATED",
    "UNVERIFIED",
}

REQUIRED_COLUMNS: Dict[str, List[str]] = {
    "stations.csv": [
        "station_id",
        "station_code",
        "station_name",
        "state",
        "division_zone",
        "configuration_type",
        "latitude",
        "longitude",
        "data_source",
        "simulation_status",
    ],
    "tracks.csv": [
        "track_id",
        "station_id",
        "track_name",
        "arrangement",
        "direction_mode",
        "maintenance_eligible",
        "operational_status",
        "shared_infrastructure_restrictions",
        "diversion_allowed_default",
        "data_source",
        "simulation_status",
    ],
    "trains.csv": [
        "train_id",
        "train_number",
        "train_name",
        "train_category",
        "priority_weight",
        "movement_type",
        "default_direction",
        "data_source",
        "simulation_status",
    ],
    "train_movements.csv": [
        "movement_id",
        "train_id",
        "station_id",
        "service_date",
        "direction",
        "scheduled_entry_time",
        "scheduled_exit_time",
        "movement_type",
        "shared_resource_id",
        "data_source",
        "simulation_status",
    ],
    "track_assignments.csv": [
        "assignment_id",
        "movement_id",
        "train_id",
        "service_date",
        "track_id",
        "assignment_source",
        "verification_status",
        "simulation_status",
    ],
    "track_occupancy.csv": [
        "occupancy_id",
        "movement_id",
        "train_id",
        "track_id",
        "occupancy_start",
        "occupancy_end",
        "occupancy_type",
        "shared_resource_id",
        "data_source",
        "simulation_status",
        "assumption_id",
    ],
    "maintenance_requests.csv": [
        "request_id",
        "station_id",
        "track_id",
        "maintenance_date",
        "maintenance_type",
        "duration_minutes",
        "clearance_before_minutes",
        "clearance_after_minutes",
        "allow_diversion",
        "status",
    ],
    "data_sources.csv": [
        "source_id",
        "source_name",
        "classification",
        "description",
        "reliability_notes",
        "last_updated",
    ],
}


def load_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"{path.name}: missing CSV header")
        rows = list(reader)
    return list(reader.fieldnames), rows


def parse_iso(value: str, label: str) -> datetime:
    try:
        return datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"Invalid ISO timestamp for {label}: {value!r}") from exc


def validate_dataset(data_dir: Path) -> list[str]:
    errors: list[str] = []

    assumptions_path = data_dir / "assumptions.json"
    if not assumptions_path.exists():
        errors.append("Missing assumptions.json")
    else:
        with assumptions_path.open("r", encoding="utf-8") as f:
            assumptions = json.load(f)
        for key in (
            "planning_horizon",
            "clearance_buffers",
            "occupancy_estimation",
            "priority_weights",
            "diversion_policy",
        ):
            if key not in assumptions:
                errors.append(f"assumptions.json missing section: {key}")

    loaded: Dict[str, list[dict[str, str]]] = {}
    for filename, required_cols in REQUIRED_COLUMNS.items():
        path = data_dir / filename
        if not path.exists():
            errors.append(f"Missing CSV file: {filename}")
            continue
        cols, rows = load_csv(path)
        missing = [c for c in required_cols if c not in cols]
        if missing:
            errors.append(f"{filename}: missing required columns {missing}")
        if not rows:
            errors.append(f"{filename}: dataset is empty")
        loaded[filename] = rows

    if errors:
        return errors

    station_ids = {r["station_id"] for r in loaded["stations.csv"]}
    track_ids = {r["track_id"] for r in loaded["tracks.csv"]}
    train_ids = {r["train_id"] for r in loaded["trains.csv"]}
    source_ids = {r["source_id"] for r in loaded["data_sources.csv"]}

    # Check data_sources classifications
    for r in loaded["data_sources.csv"]:
        if r["classification"] not in VALID_PROVENANCE:
            errors.append(
                f"data_sources.csv ({r['source_id']}): invalid classification {r['classification']}"
            )

    # Check unique movement IDs and valid timestamps
    movement_ids: Set[str] = set()
    for r in loaded["train_movements.csv"]:
        mid = r["movement_id"]
        if mid in movement_ids:
            errors.append(f"Duplicate movement_id: {mid}")
        movement_ids.add(mid)
        if r["train_id"] not in train_ids:
            errors.append(f"train_movements.csv ({mid}): unknown train_id {r['train_id']}")
        if r["station_id"] not in station_ids:
            errors.append(f"train_movements.csv ({mid}): unknown station_id {r['station_id']}")
        if r["data_source"] not in source_ids:
            errors.append(f"train_movements.csv ({mid}): unknown data_source {r['data_source']}")
        if r["simulation_status"] not in VALID_PROVENANCE:
            errors.append(
                f"train_movements.csv ({mid}): invalid simulation_status {r['simulation_status']}"
            )
        if r["movement_type"] not in {"STOPPING", "PASSING"}:
            errors.append(
                f"train_movements.csv ({mid}): invalid movement_type {r['movement_type']}"
            )
        entry_dt = parse_iso(r["scheduled_entry_time"], f"{mid}.scheduled_entry_time")
        exit_dt = parse_iso(r["scheduled_exit_time"], f"{mid}.scheduled_exit_time")
        if exit_dt <= entry_dt:
            errors.append(f"train_movements.csv ({mid}): scheduled_exit_time <= scheduled_entry_time")

    # Check track assignments
    assignment_ids: Set[str] = set()
    assigned_movements: Set[str] = set()
    for r in loaded["track_assignments.csv"]:
        aid = r["assignment_id"]
        if aid in assignment_ids:
            errors.append(f"Duplicate assignment_id: {aid}")
        assignment_ids.add(aid)
        if r["movement_id"] not in movement_ids:
            errors.append(f"track_assignments.csv ({aid}): unknown movement_id {r['movement_id']}")
        if r["track_id"] not in track_ids:
            errors.append(f"track_assignments.csv ({aid}): unknown track_id {r['track_id']}")
        if r["simulation_status"] not in VALID_PROVENANCE:
            errors.append(
                f"track_assignments.csv ({aid}): invalid simulation_status {r['simulation_status']}"
            )
        assigned_movements.add(r["movement_id"])

    unassigned = movement_ids - assigned_movements
    if unassigned:
        errors.append(f"Movements without track assignments: {sorted(unassigned)}")

    # Check track occupancy
    occ_ids: Set[str] = set()
    for r in loaded["track_occupancy.csv"]:
        oid = r["occupancy_id"]
        if oid in occ_ids:
            errors.append(f"Duplicate occupancy_id: {oid}")
        occ_ids.add(oid)
        if r["movement_id"] not in movement_ids:
            errors.append(f"track_occupancy.csv ({oid}): unknown movement_id {r['movement_id']}")
        if r["track_id"] not in track_ids:
            errors.append(f"track_occupancy.csv ({oid}): unknown track_id {r['track_id']}")
        if r["simulation_status"] not in VALID_PROVENANCE:
            errors.append(
                f"track_occupancy.csv ({oid}): invalid simulation_status {r['simulation_status']}"
            )
        start_dt = parse_iso(r["occupancy_start"], f"{oid}.occupancy_start")
        end_dt = parse_iso(r["occupancy_end"], f"{oid}.occupancy_end")
        if end_dt <= start_dt:
            errors.append(f"track_occupancy.csv ({oid}): occupancy_end <= occupancy_start")

    # Check maintenance requests
    for r in loaded["maintenance_requests.csv"]:
        rid = r["request_id"]
        if r["station_id"] not in station_ids:
            errors.append(f"maintenance_requests.csv ({rid}): unknown station_id {r['station_id']}")
        if r["track_id"] not in track_ids:
            errors.append(f"maintenance_requests.csv ({rid}): unknown track_id {r['track_id']}")
        if int(r["duration_minutes"]) <= 0:
            errors.append(f"maintenance_requests.csv ({rid}): duration_minutes must be > 0")

    return errors


def main() -> int:
    data_dir = Path(__file__).resolve().parent
    errors = validate_dataset(data_dir)
    if errors:
        print("DATA VALIDATION FAILED:")
        for err in errors:
            print(f" - {err}")
        return 1
    print(f"DATA VALIDATION PASSED for {data_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

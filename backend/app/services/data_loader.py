"""CSV and JSON dataset loader with integrity checks and SQLite seeding."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import pandas as pd
from sqlalchemy.orm import Session

from app.config import DATA_DIR, load_default_assumptions
from app.models import (
    DataSource,
    MaintenanceRequest,
    Station,
    SystemSetting,
    Track,
    TrackAssignment,
    TrackOccupancy,
    Train,
    TrainMovement,
)

VALID_PROVENANCE = {
    "VERIFIED_OFFICIAL",
    "PUBLIC_REFERENCE",
    "SIMULATED",
    "ESTIMATED",
    "UNVERIFIED",
}


def _parse_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in {"true", "1", "yes"}


def _clean_str(val: Any) -> str:
    if pd.isna(val):
        return ""
    return str(val).strip()


def validate_dataframes(
    trains_df: pd.DataFrame,
    movements_df: pd.DataFrame,
    assignments_df: pd.DataFrame,
    occupancy_df: pd.DataFrame,
) -> None:
    """Validate duplicate IDs, provenance tags, and time ordering before DB insertion."""
    if trains_df["train_id"].duplicated().any():
        dupes = trains_df.loc[trains_df["train_id"].duplicated(), "train_id"].tolist()
        raise ValueError(f"Duplicate train_id records found: {dupes}")

    if movements_df["movement_id"].duplicated().any():
        dupes = movements_df.loc[movements_df["movement_id"].duplicated(), "movement_id"].tolist()
        raise ValueError(f"Duplicate movement_id records found: {dupes}")

    for _, row in movements_df.iterrows():
        status = _clean_str(row["simulation_status"])
        if status not in VALID_PROVENANCE:
            raise ValueError(f"Invalid simulation_status {status!r} for movement {row['movement_id']}")
        entry_dt = datetime.fromisoformat(_clean_str(row["scheduled_entry_time"]))
        exit_dt = datetime.fromisoformat(_clean_str(row["scheduled_exit_time"]))
        if exit_dt <= entry_dt:
            raise ValueError(
                f"Invalid movement window for {row['movement_id']}: exit time <= entry time"
            )

    if assignments_df["assignment_id"].duplicated().any():
        dupes = assignments_df.loc[
            assignments_df["assignment_id"].duplicated(), "assignment_id"
        ].tolist()
        raise ValueError(f"Duplicate assignment_id records found: {dupes}")

    for _, row in occupancy_df.iterrows():
        occ_start = datetime.fromisoformat(_clean_str(row["occupancy_start"]))
        occ_end = datetime.fromisoformat(_clean_str(row["occupancy_end"]))
        if occ_end <= occ_start:
            raise ValueError(
                f"Invalid occupancy interval for {row['occupancy_id']}: end <= start"
            )


def seed_database_from_csv(db: Session, data_dir: Path = DATA_DIR) -> Dict[str, int]:
    """Seed SQLite tables from CSV files if the database is empty."""
    existing_stations = db.query(Station).count()
    if existing_stations > 0:
        return {"seeded": 0}

    sources_df = pd.read_csv(data_dir / "data_sources.csv", dtype=str).fillna("")
    stations_df = pd.read_csv(data_dir / "stations.csv").fillna("")
    tracks_df = pd.read_csv(data_dir / "tracks.csv").fillna("")
    trains_df = pd.read_csv(data_dir / "trains.csv").fillna("")
    movements_df = pd.read_csv(data_dir / "train_movements.csv", dtype=str).fillna("")
    assignments_df = pd.read_csv(data_dir / "track_assignments.csv", dtype=str).fillna("")
    occupancy_df = pd.read_csv(data_dir / "track_occupancy.csv", dtype=str).fillna("")
    requests_df = pd.read_csv(data_dir / "maintenance_requests.csv", dtype=str).fillna("")

    validate_dataframes(trains_df, movements_df, assignments_df, occupancy_df)

    for _, r in sources_df.iterrows():
        db.add(
            DataSource(
                source_id=_clean_str(r["source_id"]),
                source_name=_clean_str(r["source_name"]),
                classification=_clean_str(r["classification"]),
                description=_clean_str(r["description"]),
                reliability_notes=_clean_str(r.get("reliability_notes", "")),
                last_updated=_clean_str(r["last_updated"]),
            )
        )

    for _, r in stations_df.iterrows():
        db.add(
            Station(
                station_id=_clean_str(r["station_id"]),
                station_code=_clean_str(r["station_code"]),
                station_name=_clean_str(r["station_name"]),
                state=_clean_str(r["state"]),
                division_zone=_clean_str(r["division_zone"]),
                configuration_type=_clean_str(r["configuration_type"]),
                latitude=float(r["latitude"]),
                longitude=float(r["longitude"]),
                data_source=_clean_str(r["data_source"]),
                simulation_status=_clean_str(r["simulation_status"]),
                notes=_clean_str(r.get("notes", "")),
            )
        )

    for _, r in tracks_df.iterrows():
        db.add(
            Track(
                track_id=_clean_str(r["track_id"]),
                station_id=_clean_str(r["station_id"]),
                track_name=_clean_str(r["track_name"]),
                arrangement=_clean_str(r["arrangement"]),
                direction_mode=_clean_str(r["direction_mode"]),
                maintenance_eligible=_parse_bool(r["maintenance_eligible"]),
                operational_status=_clean_str(r["operational_status"]),
                shared_infrastructure_restrictions=_clean_str(
                    r.get("shared_infrastructure_restrictions", "")
                ),
                diversion_allowed_default=_parse_bool(r["diversion_allowed_default"]),
                data_source=_clean_str(r["data_source"]),
                simulation_status=_clean_str(r["simulation_status"]),
            )
        )

    for _, r in trains_df.iterrows():
        db.add(
            Train(
                train_id=_clean_str(r["train_id"]),
                train_number=_clean_str(r["train_number"]),
                train_name=_clean_str(r["train_name"]),
                train_category=_clean_str(r["train_category"]),
                priority_weight=float(r["priority_weight"]),
                movement_type=_clean_str(r["movement_type"]),
                default_direction=_clean_str(r["default_direction"]),
                data_source=_clean_str(r["data_source"]),
                simulation_status=_clean_str(r["simulation_status"]),
            )
        )

    for _, r in movements_df.iterrows():
        db.add(
            TrainMovement(
                movement_id=_clean_str(r["movement_id"]),
                train_id=_clean_str(r["train_id"]),
                station_id=_clean_str(r["station_id"]),
                service_date=_clean_str(r["service_date"]),
                direction=_clean_str(r["direction"]),
                scheduled_entry_time=_clean_str(r["scheduled_entry_time"]),
                scheduled_exit_time=_clean_str(r["scheduled_exit_time"]),
                movement_type=_clean_str(r["movement_type"]),
                shared_resource_id=_clean_str(r.get("shared_resource_id", "")),
                data_source=_clean_str(r["data_source"]),
                simulation_status=_clean_str(r["simulation_status"]),
            )
        )

    for _, r in assignments_df.iterrows():
        db.add(
            TrackAssignment(
                assignment_id=_clean_str(r["assignment_id"]),
                movement_id=_clean_str(r["movement_id"]),
                train_id=_clean_str(r["train_id"]),
                service_date=_clean_str(r["service_date"]),
                track_id=_clean_str(r["track_id"]),
                assignment_source=_clean_str(r["assignment_source"]),
                verification_status=_clean_str(r["verification_status"]),
                simulation_status=_clean_str(r["simulation_status"]),
            )
        )

    for _, r in occupancy_df.iterrows():
        db.add(
            TrackOccupancy(
                occupancy_id=_clean_str(r["occupancy_id"]),
                movement_id=_clean_str(r["movement_id"]),
                train_id=_clean_str(r["train_id"]),
                track_id=_clean_str(r["track_id"]),
                occupancy_start=_clean_str(r["occupancy_start"]),
                occupancy_end=_clean_str(r["occupancy_end"]),
                occupancy_type=_clean_str(r["occupancy_type"]),
                shared_resource_id=_clean_str(r.get("shared_resource_id", "")),
                data_source=_clean_str(r["data_source"]),
                simulation_status=_clean_str(r["simulation_status"]),
                assumption_id=_clean_str(r["assumption_id"]),
            )
        )

    for _, r in requests_df.iterrows():
        db.add(
            MaintenanceRequest(
                request_id=_clean_str(r["request_id"]),
                station_id=_clean_str(r["station_id"]),
                track_id=_clean_str(r["track_id"]),
                maintenance_date=_clean_str(r["maintenance_date"]),
                maintenance_type=_clean_str(r["maintenance_type"]),
                duration_minutes=int(r["duration_minutes"]),
                clearance_before_minutes=int(r["clearance_before_minutes"]),
                clearance_after_minutes=int(r["clearance_after_minutes"]),
                allow_diversion=_parse_bool(r["allow_diversion"]),
                status=_clean_str(r["status"]),
                selected_window_start=_clean_str(r.get("selected_window_start", "")),
                selected_window_end=_clean_str(r.get("selected_window_end", "")),
                notes=_clean_str(r.get("notes", "")),
                created_at=_clean_str(
                    r.get("created_at") or datetime.now(timezone.utc).isoformat()
                ),
            )
        )

    assumptions = load_default_assumptions()
    db.add(
        SystemSetting(
            key="assumptions",
            value_json=json.dumps(assumptions),
            updated_at=datetime.now(timezone.utc).isoformat(),
        )
    )
    db.commit()
    return {"seeded": 1, "movements": len(movements_df), "occupancies": len(occupancy_df)}

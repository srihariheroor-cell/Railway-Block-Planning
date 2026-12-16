"""Reference data, train schedules, data-quality warnings, and settings endpoints."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    DataSource,
    Station,
    Track,
    TrackAssignment,
    TrackOccupancy,
    Train,
    TrainMovement,
)
from app.schemas import (
    DataQualitySummaryOut,
    DataSourceOut,
    OccupancyOut,
    ScheduleItemOut,
    SettingsPayload,
    StationOut,
    TrackOut,
    TrainOut,
)
from app.services.occupancy import find_missing_occupancy_movements
from app.services.planner_service import (
    get_assumptions,
    recompute_estimated_occupancies,
    save_assumptions,
)

router = APIRouter(prefix="/api", tags=["reference"])


@router.get("/stations", response_model=List[StationOut])
async def list_stations(db: Session = Depends(get_db)) -> List[Station]:
    return db.query(Station).order_by(Station.station_id).all()


@router.get("/tracks", response_model=List[TrackOut])
async def list_tracks(
    station_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[Track]:
    query = db.query(Track)
    if station_id:
        query = query.filter(Track.station_id == station_id)
    return query.order_by(Track.track_id).all()


@router.get("/trains", response_model=List[TrainOut])
async def list_trains(db: Session = Depends(get_db)) -> List[Train]:
    return db.query(Train).order_by(Train.train_number).all()


@router.get("/data-sources", response_model=List[DataSourceOut])
async def list_data_sources(db: Session = Depends(get_db)) -> List[DataSource]:
    return db.query(DataSource).order_by(DataSource.source_id).all()


@router.get("/schedules", response_model=List[ScheduleItemOut])
async def list_schedules(
    service_date: Optional[str] = Query(default=None),
    track_id: Optional[str] = Query(default=None),
    station_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[ScheduleItemOut]:
    trains = {t.train_id: t for t in db.query(Train).all()}
    assignments = {a.movement_id: a for a in db.query(TrackAssignment).all()}
    occ_by_mov: Dict[str, List[TrackOccupancy]] = {}
    for occ in db.query(TrackOccupancy).all():
        occ_by_mov.setdefault(occ.movement_id, []).append(occ)

    mov_query = db.query(TrainMovement)
    if service_date:
        mov_query = mov_query.filter(TrainMovement.service_date == service_date)
    if station_id:
        mov_query = mov_query.filter(TrainMovement.station_id == station_id)

    items: List[ScheduleItemOut] = []
    for mov in mov_query.order_by(TrainMovement.scheduled_entry_time).all():
        asg = assignments.get(mov.movement_id)
        assigned_track = asg.track_id if asg else "UNASSIGNED"
        if track_id and assigned_track != track_id:
            continue
        trn = trains.get(mov.train_id)
        mov_occs = occ_by_mov.get(mov.movement_id, [])
        items.append(
            ScheduleItemOut(
                movement_id=mov.movement_id,
                train_id=mov.train_id,
                train_number=trn.train_number if trn else mov.train_id,
                train_name=trn.train_name if trn else mov.train_id,
                train_category=trn.train_category if trn else "UNKNOWN",
                priority_weight=trn.priority_weight if trn else 0.0,
                station_id=mov.station_id,
                service_date=mov.service_date,
                direction=mov.direction,
                scheduled_entry_time=mov.scheduled_entry_time,
                scheduled_exit_time=mov.scheduled_exit_time,
                movement_type=mov.movement_type,
                assigned_track_id=assigned_track,
                verification_status=asg.verification_status if asg else "UNVERIFIED",
                shared_resource_id=mov.shared_resource_id,
                data_source=mov.data_source,
                simulation_status=mov.simulation_status,
                occupancies=[OccupancyOut.model_validate(o) for o in mov_occs],
            )
        )
    return items


@router.get("/data-quality", response_model=DataQualitySummaryOut)
async def data_quality_summary(
    service_date: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> DataQualitySummaryOut:
    counts: Dict[str, int] = {}
    for model in (Station, Track, Train, TrainMovement, TrackOccupancy):
        for row in db.query(model).all():
            cls = row.simulation_status
            counts[cls] = counts.get(cls, 0) + 1

    assignments = {a.movement_id: a.track_id for a in db.query(TrackAssignment).all()}
    unverified_assignments = (
        db.query(TrackAssignment)
        .filter(TrackAssignment.verification_status != "VERIFIED_OFFICIAL")
        .count()
    )
    movements = [
        {
            "movement_id": m.movement_id,
            "service_date": m.service_date,
            "scheduled_entry_time": m.scheduled_entry_time,
            "scheduled_exit_time": m.scheduled_exit_time,
            "shared_resource_id": m.shared_resource_id,
        }
        for m in db.query(TrainMovement).all()
    ]
    occupancies = [
        {
            "movement_id": o.movement_id,
            "track_id": o.track_id,
            "occupancy_start": o.occupancy_start,
            "occupancy_end": o.occupancy_end,
        }
        for o in db.query(TrackOccupancy).all()
    ]
    check_date = service_date or "2026-12-17"
    missing_occs = find_missing_occupancy_movements(
        movements, assignments, occupancies, "TRK_A", check_date
    )

    warnings: List[str] = []
    if counts.get("SIMULATED", 0) > 0 or counts.get("ESTIMATED", 0) > 0:
        warnings.append(
            "Prototype dataset uses SIMULATED train schedules and ESTIMATED occupancy windows (not live Indian Railways data)."
        )
    if unverified_assignments > 0:
        warnings.append(
            f"{unverified_assignments} physical track assignments have UNVERIFIED status; Track A/B direction assumptions are not official."
        )
    if missing_occs:
        warnings.append(
            f"Missing Track A occupancy records detected for movements on {check_date}: {', '.join(missing_occs)}."
        )

    return DataQualitySummaryOut(
        warnings=warnings,
        counts_by_classification=counts,
        missing_occupancy_movements=missing_occs,
        unverified_track_assignments=unverified_assignments,
    )


@router.get("/settings", response_model=SettingsPayload)
async def get_settings(db: Session = Depends(get_db)) -> SettingsPayload:
    assumptions = get_assumptions(db)
    return SettingsPayload(assumptions=assumptions)


@router.put("/settings", response_model=SettingsPayload)
async def update_settings(payload: SettingsPayload, db: Session = Depends(get_db)) -> SettingsPayload:
    required_keys = {
        "planning_horizon",
        "clearance_buffers",
        "occupancy_estimation",
        "priority_weights",
        "operational_penalties",
        "diversion_policy",
    }
    missing = required_keys - set(payload.assumptions.keys())
    if missing:
        raise HTTPException(
            status_code=422, detail=f"Settings missing required sections: {sorted(missing)}"
        )

    saved = save_assumptions(db, payload.assumptions)
    return SettingsPayload(assumptions=saved["assumptions"], updated_at=saved["updated_at"])


@router.post("/occupancy/recompute")
async def recompute_occupancy(db: Session = Depends(get_db)) -> Dict[str, Any]:
    count = recompute_estimated_occupancies(db)
    return {"status": "recomputed", "occupancy_records_created": count}

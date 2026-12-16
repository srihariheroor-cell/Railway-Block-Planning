"""Maintenance requests and optimization recommendations endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MaintenanceRequest, Station, Track
from app.schemas import (
    MaintenanceRequestCreate,
    MaintenanceRequestOut,
    RecommendationBundleOut,
    SelectWindowRequest,
)
from app.services.planner_service import (
    build_recommendation_bundle,
    generate_recommendations_for_request,
    get_assumptions,
)

router = APIRouter(prefix="/api", tags=["maintenance"])


@router.get("/maintenance-requests", response_model=List[MaintenanceRequestOut])
async def list_maintenance_requests(db: Session = Depends(get_db)) -> List[MaintenanceRequest]:
    return (
        db.query(MaintenanceRequest)
        .order_by(MaintenanceRequest.created_at.desc())
        .all()
    )


@router.post(
    "/maintenance-requests",
    response_model=MaintenanceRequestOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_maintenance_request(
    payload: MaintenanceRequestCreate, db: Session = Depends(get_db)
) -> MaintenanceRequest:
    station = db.query(Station).filter(Station.station_id == payload.station_id).first()
    if station is None:
        raise HTTPException(
            status_code=404, detail=f"Station {payload.station_id!r} not found"
        )

    track = (
        db.query(Track)
        .filter(Track.track_id == payload.track_id, Track.station_id == payload.station_id)
        .first()
    )
    if track is None:
        raise HTTPException(
            status_code=404,
            detail=f"Track {payload.track_id!r} not found at station {payload.station_id!r}",
        )

    assumptions = get_assumptions(db)
    buf_cfg = assumptions.get("clearance_buffers", {})
    min_buf = int(buf_cfg.get("min_allowed_minutes", 0))
    max_buf = int(buf_cfg.get("max_allowed_minutes", 120))
    if not (min_buf <= payload.clearance_before_minutes <= max_buf) or not (
        min_buf <= payload.clearance_after_minutes <= max_buf
    ):
        raise HTTPException(
            status_code=422,
            detail=f"Clearance buffers must be between {min_buf} and {max_buf} minutes.",
        )

    request_id = f"REQ_{payload.maintenance_date.replace('-', '')}_{uuid.uuid4().hex[:6].upper()}"
    new_req = MaintenanceRequest(
        request_id=request_id,
        station_id=payload.station_id,
        track_id=payload.track_id,
        maintenance_date=payload.maintenance_date,
        maintenance_type=payload.maintenance_type.strip().upper(),
        duration_minutes=payload.duration_minutes,
        clearance_before_minutes=payload.clearance_before_minutes,
        clearance_after_minutes=payload.clearance_after_minutes,
        allow_diversion=payload.allow_diversion,
        diversion_infrastructure_verified=payload.diversion_infrastructure_verified,
        diversion_capacity_verified=payload.diversion_capacity_verified,
        diversion_direction_compatible=payload.diversion_direction_compatible,
        diversion_operating_permission=payload.diversion_operating_permission,
        status="PENDING",
        selected_window_start="",
        selected_window_end="",
        notes=payload.notes.strip(),
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    db.add(new_req)
    db.commit()
    db.refresh(new_req)
    return new_req


@router.get("/maintenance-requests/{request_id}", response_model=MaintenanceRequestOut)
async def get_maintenance_request(
    request_id: str, db: Session = Depends(get_db)
) -> MaintenanceRequest:
    req = (
        db.query(MaintenanceRequest)
        .filter(MaintenanceRequest.request_id == request_id)
        .first()
    )
    if req is None:
        raise HTTPException(
            status_code=404, detail=f"Maintenance request {request_id!r} not found"
        )
    return req


@router.post("/maintenance-requests/{request_id}/select-window", response_model=MaintenanceRequestOut)
async def select_maintenance_window(
    request_id: str,
    payload: SelectWindowRequest,
    db: Session = Depends(get_db),
) -> MaintenanceRequest:
    req = (
        db.query(MaintenanceRequest)
        .filter(MaintenanceRequest.request_id == request_id)
        .first()
    )
    if req is None:
        raise HTTPException(
            status_code=404, detail=f"Maintenance request {request_id!r} not found"
        )
    if req.status == "INFEASIBLE":
        raise HTTPException(
            status_code=422,
            detail="Cannot select a maintenance window for an infeasible request.",
        )
    req.selected_window_start = payload.window_start
    req.selected_window_end = payload.window_end
    req.status = "APPROVED"
    db.commit()
    db.refresh(req)
    return req


@router.get("/recommendations/{request_id}", response_model=RecommendationBundleOut)
async def get_recommendations(
    request_id: str, db: Session = Depends(get_db)
) -> RecommendationBundleOut:
    req = (
        db.query(MaintenanceRequest)
        .filter(MaintenanceRequest.request_id == request_id)
        .first()
    )
    if req is None:
        raise HTTPException(
            status_code=404, detail=f"Maintenance request {request_id!r} not found"
        )
    bundle = build_recommendation_bundle(db, req)
    return RecommendationBundleOut.model_validate(bundle)


@router.post("/recommendations/{request_id}/generate", response_model=RecommendationBundleOut)
async def generate_recommendations(
    request_id: str, db: Session = Depends(get_db)
) -> RecommendationBundleOut:
    req = (
        db.query(MaintenanceRequest)
        .filter(MaintenanceRequest.request_id == request_id)
        .first()
    )
    if req is None:
        raise HTTPException(
            status_code=404, detail=f"Maintenance request {request_id!r} not found"
        )
    bundle = generate_recommendations_for_request(db, req)
    return RecommendationBundleOut.model_validate(bundle)

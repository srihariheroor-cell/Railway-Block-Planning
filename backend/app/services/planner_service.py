"""Service orchestration connecting SQLite records, occupancy estimation, and OR-Tools."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.config import load_default_assumptions
from app.models import (
    MaintenanceRecommendation,
    MaintenanceRequest,
    SystemSetting,
    Track,
    TrackAssignment,
    TrackOccupancy,
    Train,
    TrainMovement,
)
from app.services.occupancy import (
    estimate_occupancy_for_movement,
    find_missing_occupancy_movements,
)
from app.services.optimizer import (
    DiversionPolicy,
    OptimizationInput,
    optimize_maintenance_windows,
)

DECISION_SUPPORT_DISCLAIMER = (
    "Decision-support prototype only. Recommendations rely on synthetic/estimated schedules and "
    "prototype priority weights. Final maintenance block authorization remains with authorized railway officials."
)


def get_assumptions(db: Session) -> Dict[str, Any]:
    row = db.query(SystemSetting).filter(SystemSetting.key == "assumptions").first()
    if row is None:
        return load_default_assumptions()
    return json.loads(row.value_json)


def save_assumptions(db: Session, assumptions: Dict[str, Any]) -> Dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    row = db.query(SystemSetting).filter(SystemSetting.key == "assumptions").first()
    if row is None:
        row = SystemSetting(key="assumptions", value_json=json.dumps(assumptions), updated_at=now_iso)
        db.add(row)
    else:
        row.value_json = json.dumps(assumptions)
        row.updated_at = now_iso
    db.commit()
    return {"assumptions": assumptions, "updated_at": now_iso}


def recompute_estimated_occupancies(db: Session) -> int:
    """Recompute ESTIMATED/SIMULATED occupancies from train movements using current settings."""
    assumptions = get_assumptions(db)
    movements = db.query(TrainMovement).all()
    assignments = {a.movement_id: a.track_id for a in db.query(TrackAssignment).all()}

    db.query(TrackOccupancy).delete()
    created = 0
    for mov in movements:
        track_id = assignments.get(mov.movement_id, "TRK_A")
        records, err = estimate_occupancy_for_movement(
            movement_id=mov.movement_id,
            train_id=mov.train_id,
            track_id=track_id,
            movement_type=mov.movement_type,
            scheduled_entry_time=mov.scheduled_entry_time,
            scheduled_exit_time=mov.scheduled_exit_time,
            assumptions=assumptions,
            shared_resource_id=mov.shared_resource_id,
        )
        if err:
            continue
        for rec in records:
            db.add(
                TrackOccupancy(
                    occupancy_id=rec.occupancy_id,
                    movement_id=rec.movement_id,
                    train_id=rec.train_id,
                    track_id=rec.track_id,
                    occupancy_start=rec.occupancy_start,
                    occupancy_end=rec.occupancy_end,
                    occupancy_type=rec.occupancy_type,
                    shared_resource_id=rec.shared_resource_id,
                    data_source=rec.data_source,
                    simulation_status=rec.simulation_status,
                    assumption_id=rec.assumption_id,
                )
            )
            created += 1
    db.commit()
    return created


def generate_recommendations_for_request(
    db: Session, request_obj: MaintenanceRequest
) -> Dict[str, Any]:
    """Run OR-Tools optimization for a maintenance request and persist top recommendations."""
    assumptions = get_assumptions(db)
    trains_map = {t.train_id: t for t in db.query(Train).all()}
    movements_orm = (
        db.query(TrainMovement)
        .filter(TrainMovement.station_id == request_obj.station_id)
        .all()
    )
    assignments_orm = db.query(TrackAssignment).all()
    assignments_by_movement = {a.movement_id: a.track_id for a in assignments_orm}
    occupancies_orm = db.query(TrackOccupancy).all()
    eligible_tracks = [
        t.track_id
        for t in db.query(Track)
        .filter(Track.station_id == request_obj.station_id, Track.maintenance_eligible.is_(True))
        .all()
    ]

    priority_weights = assumptions.get("priority_weights", {})
    movements_dicts: List[Dict[str, Any]] = []
    for mov in movements_orm:
        trn = trains_map.get(mov.train_id)
        cat = trn.train_category if trn else "EXPRESS"
        p_weight = float(priority_weights.get(cat, trn.priority_weight if trn else 5.0))
        movements_dicts.append(
            {
                "movement_id": mov.movement_id,
                "train_id": mov.train_id,
                "train_number": trn.train_number if trn else mov.train_id,
                "train_name": trn.train_name if trn else mov.train_id,
                "train_category": cat,
                "priority_weight": p_weight,
                "station_id": mov.station_id,
                "service_date": mov.service_date,
                "scheduled_entry_time": mov.scheduled_entry_time,
                "scheduled_exit_time": mov.scheduled_exit_time,
                "movement_type": mov.movement_type,
                "shared_resource_id": mov.shared_resource_id,
                "simulation_status": mov.simulation_status,
            }
        )

    occupancies_dicts: List[Dict[str, Any]] = [
        {
            "occupancy_id": o.occupancy_id,
            "movement_id": o.movement_id,
            "train_id": o.train_id,
            "track_id": o.track_id,
            "occupancy_start": o.occupancy_start,
            "occupancy_end": o.occupancy_end,
            "occupancy_type": o.occupancy_type,
            "shared_resource_id": o.shared_resource_id,
            "data_source": o.data_source,
            "simulation_status": o.simulation_status,
            "assumption_id": o.assumption_id,
        }
        for o in occupancies_orm
    ]

    missing_movs = find_missing_occupancy_movements(
        movements_dicts,
        assignments_by_movement,
        occupancies_dicts,
        request_obj.track_id,
        request_obj.maintenance_date,
    )

    diversion_cfg = assumptions.get("diversion_policy", {})
    policy = DiversionPolicy(
        allow_diversion=bool(request_obj.allow_diversion),
        infrastructure_verified=bool(
            request_obj.diversion_infrastructure_verified
            or diversion_cfg.get("diversion_infrastructure_verified", False)
        ),
        capacity_verified=bool(
            request_obj.diversion_capacity_verified
            or diversion_cfg.get("diversion_capacity_verified", False)
        ),
        direction_compatible=bool(
            request_obj.diversion_direction_compatible
            or diversion_cfg.get("diversion_direction_compatible", False)
        ),
        operating_permission=bool(
            request_obj.diversion_operating_permission
            or diversion_cfg.get("diversion_operating_permission", False)
        ),
    )

    opt_result = optimize_maintenance_windows(
        OptimizationInput(
            station_id=request_obj.station_id,
            track_id=request_obj.track_id,
            maintenance_date=request_obj.maintenance_date,
            duration_minutes=request_obj.duration_minutes,
            clearance_before_minutes=request_obj.clearance_before_minutes,
            clearance_after_minutes=request_obj.clearance_after_minutes,
            movements=movements_dicts,
            assignments_by_movement=assignments_by_movement,
            occupancies=occupancies_dicts,
            assumptions=assumptions,
            diversion_policy=policy,
            missing_occupancy_movements=missing_movs,
            maintenance_eligible_tracks=eligible_tracks or ["TRK_A"],
        )
    )

    # Persist latest recommendations cleanly
    db.query(MaintenanceRecommendation).filter(
        MaintenanceRecommendation.request_id == request_obj.request_id
    ).delete()

    now_iso = datetime.now(timezone.utc).isoformat()
    if opt_result.recommendations:
        for rec in opt_result.recommendations:
            db.add(
                MaintenanceRecommendation(
                    request_id=request_obj.request_id,
                    rank=rec["rank"],
                    window_start=rec["window_start"],
                    window_end=rec["window_end"],
                    duration_minutes=rec["duration_minutes"],
                    disruption_score=rec["disruption_score"],
                    feasibility_status=rec["feasibility_status"],
                    explanation=rec["explanation"],
                    affected_movements_json=json.dumps(rec["relevant_movements"]),
                    score_breakdown_json=json.dumps(rec["score_breakdown"]),
                    provenance_warning=rec["provenance_warning"],
                    rejected_summary_json=json.dumps(opt_result.rejected_windows),
                    created_at=now_iso,
                )
            )
        if request_obj.status != "APPROVED":
            request_obj.status = "RECOMMENDED"
    else:
        # Store an explicit infeasible audit record (rank 0) so GET /recommendations still returns full rejection reasons
        db.add(
            MaintenanceRecommendation(
                request_id=request_obj.request_id,
                rank=0,
                window_start="",
                window_end="",
                duration_minutes=request_obj.duration_minutes,
                disruption_score=0.0,
                feasibility_status="INFEASIBLE",
                explanation=opt_result.status_message,
                affected_movements_json="[]",
                score_breakdown_json=json.dumps({"feasible_count": 0}),
                provenance_warning="; ".join(opt_result.data_provenance_warnings),
                rejected_summary_json=json.dumps(opt_result.rejected_windows),
                created_at=now_iso,
            )
        )
        request_obj.status = "INFEASIBLE"
        request_obj.selected_window_start = ""
        request_obj.selected_window_end = ""

    db.commit()
    db.refresh(request_obj)
    return build_recommendation_bundle(db, request_obj, opt_result)


def build_recommendation_bundle(
    db: Session, request_obj: MaintenanceRequest, live_result=None
) -> Dict[str, Any]:
    """Assemble RecommendationBundleOut payload from persisted records (or auto-generate if missing)."""
    rows = (
        db.query(MaintenanceRecommendation)
        .filter(MaintenanceRecommendation.request_id == request_obj.request_id)
        .order_by(MaintenanceRecommendation.rank.asc())
        .all()
    )
    if not rows:
        return generate_recommendations_for_request(db, request_obj)

    assumptions = get_assumptions(db)
    target_date = request_obj.maintenance_date
    relevant_occs = [
        o
        for o in db.query(TrackOccupancy).all()
        if o.occupancy_start.startswith(target_date) or o.occupancy_end.startswith(target_date)
    ]

    feasible_rows = [r for r in rows if r.rank > 0 and r.feasibility_status == "FEASIBLE"]
    rejected_windows = json.loads(rows[0].rejected_summary_json) if rows else []

    if live_result is not None:
        warnings = live_result.data_provenance_warnings
        status_message = live_result.status_message
        feasible_count = live_result.feasible_count
    else:
        warnings = [
            "Recommendations rely on ESTIMATED, SIMULATED demonstration data, not verified live Indian Railways telemetry.",
            DECISION_SUPPORT_DISCLAIMER,
        ]
        if feasible_rows:
            status_message = f"Loaded {len(feasible_rows)} recommended feasible maintenance window(s)."
        else:
            status_message = rows[0].explanation
        feasible_count = len(feasible_rows)

    recommendations = [
        {
            "rank": r.rank,
            "window_start": r.window_start,
            "window_end": r.window_end,
            "duration_minutes": r.duration_minutes,
            "disruption_score": r.disruption_score,
            "feasibility_status": r.feasibility_status,
            "explanation": r.explanation,
            "relevant_movements": json.loads(r.affected_movements_json),
            "score_breakdown": json.loads(r.score_breakdown_json),
            "provenance_warning": r.provenance_warning,
        }
        for r in feasible_rows
    ]

    return {
        "request": request_obj,
        "has_feasible_window": len(recommendations) > 0,
        "feasible_count": feasible_count,
        "status_message": status_message,
        "recommendations": recommendations,
        "rejected_windows": rejected_windows,
        "data_provenance_warnings": warnings,
        "relevant_track_occupancies": relevant_occs,
        "decision_support_disclaimer": DECISION_SUPPORT_DISCLAIMER,
    }

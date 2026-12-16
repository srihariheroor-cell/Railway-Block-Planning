"""Tests for configurable stopping vs passing occupancy estimation and missing-data detection."""

from __future__ import annotations

from copy import deepcopy

from app.config import load_default_assumptions
from app.services.occupancy import (
    estimate_occupancy_for_movement,
    find_missing_occupancy_movements,
)


def test_stopping_train_uses_approach_and_departure_margins():
    assumptions = load_default_assumptions()
    assumptions["occupancy_estimation"]["stopping_approach_margin_minutes"] = 7
    assumptions["occupancy_estimation"]["stopping_departure_margin_minutes"] = 4

    records, err = estimate_occupancy_for_movement(
        movement_id="MOV_S1",
        train_id="TRN_1",
        track_id="TRK_A",
        movement_type="STOPPING",
        scheduled_entry_time="2026-12-17T10:00:00+05:30",
        scheduled_exit_time="2026-12-17T10:10:00+05:30",
        assumptions=assumptions,
    )
    assert err is None
    assert len(records) == 1
    rec = records[0]
    assert rec.occupancy_type == "STOPPING_MODEL"
    assert rec.simulation_status == "ESTIMATED"
    assert rec.occupancy_start == "2026-12-17T09:53:00+05:30"
    assert rec.occupancy_end == "2026-12-17T10:14:00+05:30"


def test_passing_train_uses_passage_duration_not_stopping_margins():
    assumptions = deepcopy(load_default_assumptions())
    # Set huge stopping margins to verify passing model completely ignores them
    assumptions["occupancy_estimation"]["stopping_approach_margin_minutes"] = 25
    assumptions["occupancy_estimation"]["stopping_departure_margin_minutes"] = 25
    assumptions["occupancy_estimation"]["passing_passage_duration_minutes"] = 8

    records, err = estimate_occupancy_for_movement(
        movement_id="MOV_P1",
        train_id="TRN_2",
        track_id="TRK_A",
        movement_type="PASSING",
        scheduled_entry_time="2026-12-17T12:00:00+05:30",
        scheduled_exit_time="2026-12-17T12:06:00+05:30",
        assumptions=assumptions,
    )
    assert err is None
    assert len(records) == 1
    rec = records[0]
    assert rec.occupancy_type == "PASSING_MODEL"
    assert rec.simulation_status == "ESTIMATED"
    assert rec.occupancy_start == "2026-12-17T12:00:00+05:30"
    assert rec.occupancy_end == "2026-12-17T12:08:00+05:30"


def test_missing_timestamps_are_never_treated_as_empty_track():
    assumptions = load_default_assumptions()
    records, err = estimate_occupancy_for_movement(
        movement_id="MOV_MISS",
        train_id="TRN_3",
        track_id="TRK_A",
        movement_type="STOPPING",
        scheduled_entry_time=None,
        scheduled_exit_time="2026-12-17T14:00:00+05:30",
        assumptions=assumptions,
    )
    assert records == []
    assert err is not None and "incomplete" in err.lower()


def test_shared_resource_on_track_b_generates_shared_crossover_record():
    assumptions = load_default_assumptions()
    records, err = estimate_occupancy_for_movement(
        movement_id="MOV_SHR",
        train_id="TRN_4",
        track_id="TRK_B",
        movement_type="STOPPING",
        scheduled_entry_time="2026-12-17T13:30:00+05:30",
        scheduled_exit_time="2026-12-17T13:38:00+05:30",
        assumptions=assumptions,
        shared_resource_id="RES_CROSSOVER_NORTH",
        target_maintenance_track_id="TRK_A",
    )
    assert err is None
    assert len(records) == 2
    shared = [r for r in records if r.occupancy_type == "SHARED_CROSSOVER"][0]
    assert shared.track_id == "TRK_A"
    assert shared.simulation_status == "SIMULATED"
    assert shared.shared_resource_id == "RES_CROSSOVER_NORTH"


def test_find_missing_occupancy_movements_flags_uncovered_track_a_movement():
    movements = [
        {
            "movement_id": "MOV_1",
            "service_date": "2026-12-17",
            "scheduled_entry_time": "2026-12-17T08:00:00+05:30",
            "scheduled_exit_time": "2026-12-17T08:10:00+05:30",
            "shared_resource_id": "",
        }
    ]
    assignments = {"MOV_1": "TRK_A"}
    missing = find_missing_occupancy_movements(movements, assignments, [], "TRK_A", "2026-12-17")
    assert missing == ["MOV_1"]

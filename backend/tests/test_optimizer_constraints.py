"""Comprehensive unit tests for OR-Tools optimization hard constraints, ranking, and edge cases."""

from __future__ import annotations

from copy import deepcopy
import pytest

from app.config import load_default_assumptions
from app.services.optimizer import (
    DiversionPolicy,
    OptimizationInput,
    optimize_maintenance_windows,
)


def _base_assumptions():
    return deepcopy(load_default_assumptions())


def _make_mov(
    mid: str,
    tid: str,
    start_iso: str,
    end_iso: str,
    category: str = "EXPRESS",
    priority: float = 7.0,
    shared_res: str = "",
):
    return {
        "movement_id": mid,
        "train_id": tid,
        "train_number": f"SYN-{tid}",
        "train_name": f"Demo {tid}",
        "train_category": category,
        "priority_weight": priority,
        "station_id": "STN_YNK",
        "service_date": start_iso[:10],
        "scheduled_entry_time": start_iso,
        "scheduled_exit_time": end_iso,
        "movement_type": "STOPPING",
        "shared_resource_id": shared_res,
        "simulation_status": "SIMULATED",
    }


def _make_occ(
    oid: str,
    mid: str,
    tid: str,
    track_id: str,
    start_iso: str,
    end_iso: str,
    occ_type: str = "STOPPING_MODEL",
    shared_res: str = "",
):
    return {
        "occupancy_id": oid,
        "movement_id": mid,
        "train_id": tid,
        "track_id": track_id,
        "occupancy_start": start_iso,
        "occupancy_end": end_iso,
        "occupancy_type": occ_type,
        "shared_resource_id": shared_res,
        "simulation_status": "ESTIMATED",
    }


def _run_opt(
    movements,
    assignments,
    occupancies,
    duration=60,
    buf_before=15,
    buf_after=15,
    date="2026-12-17",
    track_id="TRK_A",
    diversion_policy=None,
    missing_movs=None,
    assumptions=None,
):
    return optimize_maintenance_windows(
        OptimizationInput(
            station_id="STN_YNK",
            track_id=track_id,
            maintenance_date=date,
            duration_minutes=duration,
            clearance_before_minutes=buf_before,
            clearance_after_minutes=buf_after,
            movements=movements,
            assignments_by_movement=assignments,
            occupancies=occupancies,
            assumptions=assumptions or _base_assumptions(),
            diversion_policy=diversion_policy or DiversionPolicy(),
            missing_occupancy_movements=missing_movs or [],
        )
    )


# 1. Track A train occupancy conflict
def test_1_track_a_occupancy_conflict_blocks_overlapping_slots():
    # Leave only 02:00-03:00 free? Let's pack Track A except 02:00-03:00, and test Track A at 01:00
    mov = [_make_mov("M1", "T1", "2026-12-17T01:00:00+05:30", "2026-12-17T01:10:00+05:30")]
    occ = [_make_occ("O1", "M1", "T1", "TRK_A", "2026-12-17T00:55:00+05:30", "2026-12-17T01:13:00+05:30")]
    res = _run_opt(mov, {"M1": "TRK_A"}, occ, duration=60, buf_before=15, buf_after=15)
    assert res.has_feasible_window is True
    for rec in res.recommendations:
        assert not (
            rec["window_start"] < "2026-12-17T01:28:00+05:30"
            and rec["window_end"] > "2026-12-17T00:40:00+05:30"
        )
    assert any(r["reason_code"] == "TRACK_OCCUPANCY_CONFLICT" for r in res.rejected_windows)


# 2. Track B train occupancy without shared-resource conflict does NOT block Track A
def test_2_track_b_occupancy_without_shared_resource_does_not_block_track_a():
    # Occupy Track B continuously every 30 min across the whole day, Track A empty
    movs = []
    occs = []
    asg = {}
    for h in range(24):
        mid = f"MB_{h:02d}"
        s = f"2026-12-17T{h:02d}:10:00+05:30"
        e = f"2026-12-17T{h:02d}:40:00+05:30"
        movs.append(_make_mov(mid, f"TB_{h}", s, e))
        occs.append(_make_occ(f"OB_{h:02d}", mid, f"TB_{h}", "TRK_B", s, e))
        asg[mid] = "TRK_B"

    res = _run_opt(movs, asg, occs, duration=120)
    assert res.has_feasible_window is True
    assert len(res.recommendations) == 3
    assert len(res.rejected_windows) == 0


# 3. Shared-resource conflict on Track B DOES block overlapping Track A windows
def test_3_shared_resource_conflict_blocks_track_a_window():
    # Only allow 02:00-04:00 on Track A via surrounding Track A trains, and put shared crossover at 02:45-03:05
    movs = [
        _make_mov("MA_1", "T1", "2026-12-17T00:00:00+05:30", "2026-12-17T01:40:00+05:30"),
        _make_mov("MA_2", "T2", "2026-12-17T04:20:00+05:30", "2026-12-17T23:55:00+05:30"),
        _make_mov(
            "MB_SHR",
            "T3",
            "2026-12-17T02:50:00+05:30",
            "2026-12-17T03:00:00+05:30",
            shared_res="RES_CROSSOVER_NORTH",
        ),
    ]
    occs = [
        _make_occ("OA_1", "MA_1", "T1", "TRK_A", "2026-12-17T00:00:00+05:30", "2026-12-17T01:40:00+05:30"),
        _make_occ("OA_2", "MA_2", "T2", "TRK_A", "2026-12-17T04:20:00+05:30", "2026-12-17T23:55:00+05:30"),
        _make_occ(
            "OB_SHR",
            "MB_SHR",
            "T3",
            "TRK_A",
            "2026-12-17T02:45:00+05:30",
            "2026-12-17T03:05:00+05:30",
            occ_type="SHARED_CROSSOVER",
            shared_res="RES_CROSSOVER_NORTH",
        ),
    ]
    res = _run_opt(
        movs,
        {"MA_1": "TRK_A", "MA_2": "TRK_A", "MB_SHR": "TRK_B"},
        occs,
        duration=120,
        buf_before=15,
        buf_after=15,
    )
    assert res.has_feasible_window is False
    assert any(r["reason_code"] == "SHARED_RESOURCE_CONFLICT" for r in res.rejected_windows)


# 4. Clearance buffer conflict (train doesn't overlap block directly, only its safety buffer)
def test_4_clearance_buffer_conflict_rejects_tight_slot():
    # Gap on Track A is exactly 02:00 to 03:00 (60 min). Request 60 min with 15m buffers -> needs 90m!
    movs = [
        _make_mov("M1", "T1", "2026-12-17T00:00:00+05:30", "2026-12-17T02:00:00+05:30"),
        _make_mov("M2", "T2", "2026-12-17T03:00:00+05:30", "2026-12-17T23:59:00+05:30"),
    ]
    occs = [
        _make_occ("O1", "M1", "T1", "TRK_A", "2026-12-17T00:00:00+05:30", "2026-12-17T02:00:00+05:30"),
        _make_occ("O2", "M2", "T2", "TRK_A", "2026-12-17T03:00:00+05:30", "2026-12-17T23:59:00+05:30"),
    ]
    # With 15m buffers: infeasible due to CLEARANCE_BUFFER_CONFLICT
    res_buf = _run_opt(movs, {"M1": "TRK_A", "M2": "TRK_A"}, occs, duration=60, buf_before=15, buf_after=15)
    assert res_buf.has_feasible_window is False
    assert any(r["reason_code"] == "CLEARANCE_BUFFER_CONFLICT" for r in res_buf.rejected_windows)

    # With 0m buffers: 02:00-03:00 IS feasible
    res_nobuf = _run_opt(movs, {"M1": "TRK_A", "M2": "TRK_A"}, occs, duration=60, buf_before=0, buf_after=0)
    assert res_nobuf.has_feasible_window is True
    assert res_nobuf.recommendations[0]["window_start"] == "2026-12-17T02:00:00+05:30"


# 5. Different maintenance durations
def test_5_different_maintenance_durations():
    # Gap 01:00 to 03:30 (150 min). With 15m buffers each side, max block is 120 min.
    movs = [
        _make_mov("M1", "T1", "2026-12-17T00:00:00+05:30", "2026-12-17T01:00:00+05:30"),
        _make_mov("M2", "T2", "2026-12-17T03:30:00+05:30", "2026-12-17T23:59:00+05:30"),
    ]
    occs = [
        _make_occ("O1", "M1", "T1", "TRK_A", "2026-12-17T00:00:00+05:30", "2026-12-17T01:00:00+05:30"),
        _make_occ("O2", "M2", "T2", "TRK_A", "2026-12-17T03:30:00+05:30", "2026-12-17T23:59:00+05:30"),
    ]
    res_90 = _run_opt(movs, {"M1": "TRK_A", "M2": "TRK_A"}, occs, duration=90)
    assert res_90.has_feasible_window is True
    assert len(res_90.recommendations) == 3  # 01:15-02:45, 01:30-03:00, 01:45-03:15

    res_150 = _run_opt(movs, {"M1": "TRK_A", "M2": "TRK_A"}, occs, duration=150)
    assert res_150.has_feasible_window is False


# 6. No feasible maintenance window (never invent fake windows)
def test_6_no_feasible_maintenance_window():
    movs = [_make_mov("M1", "T1", "2026-12-17T00:00:00+05:30", "2026-12-17T23:55:00+05:30")]
    occs = [_make_occ("O1", "M1", "T1", "TRK_A", "2026-12-17T00:00:00+05:30", "2026-12-17T23:55:00+05:30")]
    res = _run_opt(movs, {"M1": "TRK_A"}, occs, duration=60)
    assert res.has_feasible_window is False
    assert res.feasible_count == 0
    assert res.recommendations == []
    assert "no feasible" in res.status_message.lower()


# 7. Fewer than three feasible windows
def test_7_fewer_than_three_feasible_windows():
    # Gap 02:00 to 03:45 (105 min). With 15m buffers -> protected block needs 90m for 60m work -> starts at 02:15 or 02:30 only (2 slots!).
    movs = [
        _make_mov("M1", "T1", "2026-12-17T00:00:00+05:30", "2026-12-17T02:00:00+05:30"),
        _make_mov("M2", "T2", "2026-12-17T03:45:00+05:30", "2026-12-17T23:59:00+05:30"),
    ]
    occs = [
        _make_occ("O1", "M1", "T1", "TRK_A", "2026-12-17T00:00:00+05:30", "2026-12-17T02:00:00+05:30"),
        _make_occ("O2", "M2", "T2", "TRK_A", "2026-12-17T03:45:00+05:30", "2026-12-17T23:59:00+05:30"),
    ]
    res = _run_opt(movs, {"M1": "TRK_A", "M2": "TRK_A"}, occs, duration=60)
    assert res.has_feasible_window is True
    assert res.feasible_count == 2
    assert len(res.recommendations) == 2
    starts = {r["window_start"] for r in res.recommendations}
    assert starts == {"2026-12-17T02:15:00+05:30", "2026-12-17T02:30:00+05:30"}


# 8. Missing occupancy data must reject feasibility, never treat as empty track
def test_8_missing_occupancy_data_rejects_feasibility():
    movs = [_make_mov("M_MISS", "T1", "2026-12-17T10:00:00+05:30", "2026-12-17T10:10:00+05:30")]
    res = _run_opt(
        movs,
        {"M_MISS": "TRK_A"},
        [],
        duration=60,
        missing_movs=["M_MISS"],
    )
    assert res.has_feasible_window is False
    assert res.recommendations == []
    assert any(r["reason_code"] == "MISSING_OCCUPANCY_DATA" for r in res.rejected_windows)


# 9. Midnight boundary handling (both 23:50->00:20 prev day spillover & 23:45->00:15 next day)
def test_9_midnight_boundary_blocks_adjacent_day_spillover():
    movs = [
        _make_mov("M_PREV", "T1", "2026-12-16T23:45:00+05:30", "2026-12-17T00:20:00+05:30"),
        _make_mov("M_NEXT", "T2", "2026-12-17T23:40:00+05:30", "2026-12-18T00:15:00+05:30"),
    ]
    occs = [
        _make_occ("O_PREV", "M_PREV", "T1", "TRK_A", "2026-12-16T23:45:00+05:30", "2026-12-17T00:20:00+05:30"),
        _make_occ("O_NEXT", "M_NEXT", "T2", "TRK_A", "2026-12-17T23:40:00+05:30", "2026-12-18T00:15:00+05:30"),
    ]
    res = _run_opt(movs, {"M_PREV": "TRK_A", "M_NEXT": "TRK_A"}, occs, duration=60, buf_before=15, buf_after=15)
    assert res.has_feasible_window is True
    for rec in res.recommendations:
        assert rec["window_start"] >= "2026-12-17T00:35:00+05:30"
        assert rec["window_end"] <= "2026-12-17T23:25:00+05:30"
    rejected_starts = {r["window_start"] for r in res.rejected_windows}
    assert "2026-12-17T00:00:00+05:30" in rejected_starts
    assert "2026-12-17T23:00:00+05:30" in rejected_starts


# 10. Invalid or duplicate train/movement records raise validation error
def test_10_invalid_or_duplicate_records_rejected():
    dup_movs = [
        _make_mov("M_DUP", "T1", "2026-12-17T08:00:00+05:30", "2026-12-17T08:10:00+05:30"),
        _make_mov("M_DUP", "T1", "2026-12-17T09:00:00+05:30", "2026-12-17T09:10:00+05:30"),
    ]
    with pytest.raises(ValueError, match="Duplicate movement_id"):
        _run_opt(dup_movs, {"M_DUP": "TRK_A"}, [])

    bad_time_movs = [
        _make_mov("M_BAD", "T1", "2026-12-17T10:00:00+05:30", "2026-12-17T09:50:00+05:30")
    ]
    with pytest.raises(ValueError, match="exit <= entry"):
        _run_opt(bad_time_movs, {"M_BAD": "TRK_A"}, [])


# 11. Diversion disabled by default (even if allow_diversion=True without full verification)
def test_11_diversion_disabled_without_all_verification_flags():
    movs = [
        _make_mov("M_ALLDAY", "T1", "2026-12-17T00:00:00+05:30", "2026-12-17T23:55:00+05:30"),
    ]
    occs = [
        _make_occ("O_ALLDAY", "M_ALLDAY", "T1", "TRK_A", "2026-12-17T00:00:00+05:30", "2026-12-17T23:55:00+05:30"),
    ]
    # Partial verification (operating_permission=False) must still disallow diversion
    partial_policy = DiversionPolicy(
        allow_diversion=True,
        infrastructure_verified=True,
        capacity_verified=True,
        direction_compatible=True,
        operating_permission=False,
    )
    res = _run_opt(movs, {"M_ALLDAY": "TRK_A"}, occs, duration=60, diversion_policy=partial_policy)
    assert res.has_feasible_window is False
    assert any("DISABLED" in w for w in res.data_provenance_warnings)


# 12. Diversion permitted ONLY when all explicitly configured conditions hold and Track B is free
def test_12_diversion_permitted_only_under_explicit_verified_conditions():
    movs = [
        _make_mov("M_BLK", "T1", "2026-12-17T00:00:00+05:30", "2026-12-17T01:30:00+05:30"),
        _make_mov("M_DIV", "T2", "2026-12-17T02:00:00+05:30", "2026-12-17T02:15:00+05:30"),
        _make_mov("M_END", "T3", "2026-12-17T03:45:00+05:30", "2026-12-17T23:55:00+05:30"),
    ]
    occs = [
        _make_occ("O_BLK", "M_BLK", "T1", "TRK_A", "2026-12-17T00:00:00+05:30", "2026-12-17T01:30:00+05:30"),
        _make_occ("O_DIV", "M_DIV", "T2", "TRK_A", "2026-12-17T02:00:00+05:30", "2026-12-17T02:15:00+05:30"),
        _make_occ("O_END", "M_END", "T3", "TRK_A", "2026-12-17T03:45:00+05:30", "2026-12-17T23:55:00+05:30"),
        # Track B is busy during 00:00-01:30 and 03:45-23:55, leaving Track B capacity free only around 02:00-02:15
        _make_occ("O_TB_BLK1", "M_BLK", "T1", "TRK_B", "2026-12-17T00:00:00+05:30", "2026-12-17T01:30:00+05:30"),
        _make_occ("O_TB_BUSY", "M_END", "T3", "TRK_B", "2026-12-17T03:45:00+05:30", "2026-12-17T23:55:00+05:30"),
    ]
    asg = {"M_BLK": "TRK_A", "M_DIV": "TRK_A", "M_END": "TRK_A"}

    # Without diversion, 90-min block in 01:30..03:45 cannot clear M_DIV at 02:00-02:15
    res_no_div = _run_opt(movs, asg, occs, duration=90, buf_before=15, buf_after=15)
    assert res_no_div.has_feasible_window is False

    # With all 5 diversion flags verified and Track B clear at 02:00-02:15, 01:45-03:15 becomes feasible
    full_policy = DiversionPolicy(
        allow_diversion=True,
        infrastructure_verified=True,
        capacity_verified=True,
        direction_compatible=True,
        operating_permission=True,
    )
    res_div = _run_opt(movs, asg, occs, duration=90, buf_before=15, buf_after=15, diversion_policy=full_policy)
    assert res_div.has_feasible_window is True
    assert "M_DIV" in res_div.recommendations[0]["score_breakdown"]["diverted_movements"]


# Hand-calculated disruption ranking verification (separate from hard constraints)
def test_hand_calculated_disruption_score_and_ranking():
    # Allow only two feasible windows:
    #  - Window 1: 02:00-03:00 (M_BLK1 ends at 01:45 -> 15m gap, priority 3.0 -> 3.0 * 1.0 * 1.5 = 4.50;
    #    M_BLK2 starts at 03:15 -> 15m gap, priority 3.0 -> 3.0 * 1.0 * 1.5 = 4.50; off-peak => exact total = 9.00)
    #  - Window 2: 08:45-09:45 (M_BLK2 ends at 08:30 -> 15m gap, priority 3.0 -> 4.50;
    #    M_EXP starts at 10:00 -> 15m gap, priority 7.0 -> 10.50; M_BLK3 at 11:00 has 75m gap -> 0.0;
    #    peak hours 8,9 -> +25.00 => exact total = 40.00)
    movs = [
        _make_mov("M_EXP", "T_EXP", "2026-12-17T10:00:00+05:30", "2026-12-17T10:20:00+05:30", "EXPRESS", 7.0),
        _make_mov("M_BLK1", "T_B1", "2026-12-17T00:00:00+05:30", "2026-12-17T01:45:00+05:30", "FREIGHT", 3.0),
        _make_mov("M_BLK2", "T_B2", "2026-12-17T03:15:00+05:30", "2026-12-17T08:30:00+05:30", "FREIGHT", 3.0),
        _make_mov("M_BLK3", "T_B3", "2026-12-17T11:00:00+05:30", "2026-12-17T23:59:00+05:30", "FREIGHT", 3.0),
    ]
    occs = [
        _make_occ("O_EXP", "M_EXP", "T_EXP", "TRK_A", "2026-12-17T10:00:00+05:30", "2026-12-17T10:20:00+05:30"),
        _make_occ("O_B1", "M_BLK1", "T_B1", "TRK_A", "2026-12-17T00:00:00+05:30", "2026-12-17T01:45:00+05:30"),
        _make_occ("O_B2", "M_BLK2", "T_B2", "TRK_A", "2026-12-17T03:15:00+05:30", "2026-12-17T08:30:00+05:30"),
        _make_occ("O_B3", "M_BLK3", "T_B3", "TRK_A", "2026-12-17T11:00:00+05:30", "2026-12-17T23:59:00+05:30"),
    ]
    asg = {"M_EXP": "TRK_A", "M_BLK1": "TRK_A", "M_BLK2": "TRK_A", "M_BLK3": "TRK_A"}
    res = _run_opt(movs, asg, occs, duration=60, buf_before=15, buf_after=15)
    assert res.has_feasible_window is True
    assert len(res.recommendations) == 2

    top1, top2 = res.recommendations[0], res.recommendations[1]
    assert top1["window_start"] == "2026-12-17T02:00:00+05:30"
    assert top1["disruption_score"] == pytest.approx(9.0, abs=0.01)

    assert top2["window_start"] == "2026-12-17T08:45:00+05:30"
    assert top2["score_breakdown"]["train_priority_impact_score"] == pytest.approx(15.0, abs=0.01)
    assert top2["score_breakdown"]["daytime_peak_penalty"] == pytest.approx(25.0, abs=0.01)
    assert top2["disruption_score"] == pytest.approx(40.0, abs=0.01)

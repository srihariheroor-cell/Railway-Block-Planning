"""Pydantic schemas for request validation and API responses."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class HealthResponse(BaseModel):
    status: str
    service: str
    database_connected: bool
    prototype_notice: str


class DataSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    source_id: str
    source_name: str
    classification: str
    description: str
    reliability_notes: str
    last_updated: str


class StationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    station_id: str
    station_code: str
    station_name: str
    state: str
    division_zone: str
    configuration_type: str
    latitude: float
    longitude: float
    data_source: str
    simulation_status: str
    notes: str


class TrackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    track_id: str
    station_id: str
    track_name: str
    arrangement: str
    direction_mode: str
    maintenance_eligible: bool
    operational_status: str
    shared_infrastructure_restrictions: str
    diversion_allowed_default: bool
    data_source: str
    simulation_status: str


class TrainOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    train_id: str
    train_number: str
    train_name: str
    train_category: str
    priority_weight: float
    movement_type: str
    default_direction: str
    data_source: str
    simulation_status: str


class OccupancyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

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


class ScheduleItemOut(BaseModel):
    movement_id: str
    train_id: str
    train_number: str
    train_name: str
    train_category: str
    priority_weight: float
    station_id: str
    service_date: str
    direction: str
    scheduled_entry_time: str
    scheduled_exit_time: str
    movement_type: str
    assigned_track_id: str
    verification_status: str
    shared_resource_id: str
    data_source: str
    simulation_status: str
    occupancies: List[OccupancyOut] = Field(default_factory=list)


class MaintenanceRequestCreate(BaseModel):
    station_id: str = Field(default="STN_YNK", min_length=1)
    track_id: str = Field(default="TRK_A", min_length=1)
    maintenance_date: str = Field(..., description="YYYY-MM-DD in IST")
    maintenance_type: str = Field(..., min_length=2, max_length=64)
    duration_minutes: int = Field(..., ge=15, le=720)
    clearance_before_minutes: int = Field(default=15, ge=0, le=120)
    clearance_after_minutes: int = Field(default=15, ge=0, le=120)
    allow_diversion: bool = False
    diversion_infrastructure_verified: bool = False
    diversion_capacity_verified: bool = False
    diversion_direction_compatible: bool = False
    diversion_operating_permission: bool = False
    notes: str = ""

    @field_validator("maintenance_date")
    @classmethod
    def validate_date_iso(cls, value: str) -> str:
        try:
            date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("maintenance_date must be a valid YYYY-MM-DD date") from exc
        return value


class MaintenanceRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    request_id: str
    station_id: str
    track_id: str
    maintenance_date: str
    maintenance_type: str
    duration_minutes: int
    clearance_before_minutes: int
    clearance_after_minutes: int
    allow_diversion: bool
    diversion_infrastructure_verified: bool
    diversion_capacity_verified: bool
    diversion_direction_compatible: bool
    diversion_operating_permission: bool
    status: str
    selected_window_start: str
    selected_window_end: str
    notes: str
    created_at: str


class SelectWindowRequest(BaseModel):
    window_start: str
    window_end: str


class RelevantMovementSummary(BaseModel):
    movement_id: str
    train_id: str
    train_number: str
    train_name: str
    train_category: str
    priority_weight: float
    track_id: str
    occupancy_start: str
    occupancy_end: str
    occupancy_type: str
    shared_resource_id: str = ""
    gap_minutes: float
    simulation_status: str


class RecommendationOut(BaseModel):
    rank: int
    window_start: str
    window_end: str
    duration_minutes: int
    disruption_score: float
    feasibility_status: str
    explanation: str
    relevant_movements: List[RelevantMovementSummary] = Field(default_factory=list)
    score_breakdown: Dict[str, Any] = Field(default_factory=dict)
    provenance_warning: str = ""


class RejectedWindowOut(BaseModel):
    window_start: str
    window_end: str
    reason_code: str
    explanation: str
    conflicting_occupancy_ids: List[str] = Field(default_factory=list)
    conflicting_trains: List[str] = Field(default_factory=list)


class RecommendationBundleOut(BaseModel):
    request: MaintenanceRequestOut
    has_feasible_window: bool
    feasible_count: int
    status_message: str
    recommendations: List[RecommendationOut] = Field(default_factory=list)
    rejected_windows: List[RejectedWindowOut] = Field(default_factory=list)
    data_provenance_warnings: List[str] = Field(default_factory=list)
    relevant_track_occupancies: List[OccupancyOut] = Field(default_factory=list)
    decision_support_disclaimer: str


class DataQualitySummaryOut(BaseModel):
    warnings: List[str]
    counts_by_classification: Dict[str, int]
    missing_occupancy_movements: List[str]
    unverified_track_assignments: int


class SettingsPayload(BaseModel):
    assumptions: Dict[str, Any]
    updated_at: Optional[str] = None

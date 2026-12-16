"""SQLAlchemy ORM models for the Railway Maintenance Block Planner."""

from __future__ import annotations

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class DataSource(Base):
    __tablename__ = "data_sources"

    source_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_name: Mapped[str] = mapped_column(String(128), nullable=False)
    classification: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    reliability_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    last_updated: Mapped[str] = mapped_column(String(32), nullable=False)


class Station(Base):
    __tablename__ = "stations"

    station_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    station_code: Mapped[str] = mapped_column(String(16), nullable=False)
    station_name: Mapped[str] = mapped_column(String(128), nullable=False)
    state: Mapped[str] = mapped_column(String(64), nullable=False)
    division_zone: Mapped[str] = mapped_column(String(128), nullable=False)
    configuration_type: Mapped[str] = mapped_column(String(32), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    data_source: Mapped[str] = mapped_column(String(64), nullable=False)
    simulation_status: Mapped[str] = mapped_column(String(32), nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")


class Track(Base):
    __tablename__ = "tracks"

    track_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    station_id: Mapped[str] = mapped_column(ForeignKey("stations.station_id"), nullable=False)
    track_name: Mapped[str] = mapped_column(String(64), nullable=False)
    arrangement: Mapped[str] = mapped_column(String(32), nullable=False)
    direction_mode: Mapped[str] = mapped_column(String(64), nullable=False)
    maintenance_eligible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    operational_status: Mapped[str] = mapped_column(String(32), nullable=False)
    shared_infrastructure_restrictions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    diversion_allowed_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    data_source: Mapped[str] = mapped_column(String(64), nullable=False)
    simulation_status: Mapped[str] = mapped_column(String(32), nullable=False)


class Train(Base):
    __tablename__ = "trains"

    train_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    train_number: Mapped[str] = mapped_column(String(32), nullable=False)
    train_name: Mapped[str] = mapped_column(String(128), nullable=False)
    train_category: Mapped[str] = mapped_column(String(64), nullable=False)
    priority_weight: Mapped[float] = mapped_column(Float, nullable=False)
    movement_type: Mapped[str] = mapped_column(String(16), nullable=False)
    default_direction: Mapped[str] = mapped_column(String(32), nullable=False)
    data_source: Mapped[str] = mapped_column(String(64), nullable=False)
    simulation_status: Mapped[str] = mapped_column(String(32), nullable=False)


class TrainMovement(Base):
    __tablename__ = "train_movements"

    movement_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    train_id: Mapped[str] = mapped_column(ForeignKey("trains.train_id"), nullable=False)
    station_id: Mapped[str] = mapped_column(ForeignKey("stations.station_id"), nullable=False)
    service_date: Mapped[str] = mapped_column(String(16), nullable=False)
    direction: Mapped[str] = mapped_column(String(32), nullable=False)
    scheduled_entry_time: Mapped[str] = mapped_column(String(64), nullable=False)
    scheduled_exit_time: Mapped[str] = mapped_column(String(64), nullable=False)
    movement_type: Mapped[str] = mapped_column(String(16), nullable=False)
    shared_resource_id: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    data_source: Mapped[str] = mapped_column(String(64), nullable=False)
    simulation_status: Mapped[str] = mapped_column(String(32), nullable=False)


class TrackAssignment(Base):
    __tablename__ = "track_assignments"

    assignment_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    movement_id: Mapped[str] = mapped_column(ForeignKey("train_movements.movement_id"), nullable=False)
    train_id: Mapped[str] = mapped_column(ForeignKey("trains.train_id"), nullable=False)
    service_date: Mapped[str] = mapped_column(String(16), nullable=False)
    track_id: Mapped[str] = mapped_column(ForeignKey("tracks.track_id"), nullable=False)
    assignment_source: Mapped[str] = mapped_column(String(64), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False)
    simulation_status: Mapped[str] = mapped_column(String(32), nullable=False)


class TrackOccupancy(Base):
    __tablename__ = "track_occupancy"

    occupancy_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    movement_id: Mapped[str] = mapped_column(ForeignKey("train_movements.movement_id"), nullable=False)
    train_id: Mapped[str] = mapped_column(ForeignKey("trains.train_id"), nullable=False)
    track_id: Mapped[str] = mapped_column(ForeignKey("tracks.track_id"), nullable=False)
    occupancy_start: Mapped[str] = mapped_column(String(64), nullable=False)
    occupancy_end: Mapped[str] = mapped_column(String(64), nullable=False)
    occupancy_type: Mapped[str] = mapped_column(String(32), nullable=False)
    shared_resource_id: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    data_source: Mapped[str] = mapped_column(String(64), nullable=False)
    simulation_status: Mapped[str] = mapped_column(String(32), nullable=False)
    assumption_id: Mapped[str] = mapped_column(String(64), nullable=False)


class MaintenanceRequest(Base):
    __tablename__ = "maintenance_requests"

    request_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    station_id: Mapped[str] = mapped_column(ForeignKey("stations.station_id"), nullable=False)
    track_id: Mapped[str] = mapped_column(ForeignKey("tracks.track_id"), nullable=False)
    maintenance_date: Mapped[str] = mapped_column(String(16), nullable=False)
    maintenance_type: Mapped[str] = mapped_column(String(64), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    clearance_before_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    clearance_after_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    allow_diversion: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    diversion_infrastructure_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    diversion_capacity_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    diversion_direction_compatible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    diversion_operating_permission: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING")
    selected_window_start: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    selected_window_end: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[str] = mapped_column(String(64), nullable=False)


class MaintenanceRecommendation(Base):
    __tablename__ = "maintenance_recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    request_id: Mapped[str] = mapped_column(
        ForeignKey("maintenance_requests.request_id"), nullable=False, index=True
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    window_start: Mapped[str] = mapped_column(String(64), nullable=False)
    window_end: Mapped[str] = mapped_column(String(64), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    disruption_score: Mapped[float] = mapped_column(Float, nullable=False)
    feasibility_status: Mapped[str] = mapped_column(String(32), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    affected_movements_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    score_breakdown_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    provenance_warning: Mapped[str] = mapped_column(Text, nullable=False, default="")
    rejected_summary_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at: Mapped[str] = mapped_column(String(64), nullable=False)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value_json: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(String(64), nullable=False)

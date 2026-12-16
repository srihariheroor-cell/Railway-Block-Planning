export type ProvenanceClass =
  | "VERIFIED_OFFICIAL"
  | "PUBLIC_REFERENCE"
  | "SIMULATED"
  | "ESTIMATED"
  | "UNVERIFIED";

export interface Station {
  station_id: string;
  station_code: string;
  station_name: string;
  state: string;
  division_zone: string;
  configuration_type: string;
  latitude: number;
  longitude: number;
  data_source: string;
  simulation_status: ProvenanceClass | string;
  notes: string;
}

export interface Track {
  track_id: string;
  station_id: string;
  track_name: string;
  arrangement: string;
  direction_mode: string;
  maintenance_eligible: boolean;
  operational_status: string;
  shared_infrastructure_restrictions: string;
  diversion_allowed_default: boolean;
  data_source: string;
  simulation_status: ProvenanceClass | string;
}

export interface Train {
  train_id: string;
  train_number: string;
  train_name: string;
  train_category: string;
  priority_weight: number;
  movement_type: "STOPPING" | "PASSING" | string;
  default_direction: string;
  data_source: string;
  simulation_status: string;
}

export interface Occupancy {
  occupancy_id: string;
  movement_id: string;
  train_id: string;
  track_id: string;
  occupancy_start: string;
  occupancy_end: string;
  occupancy_type: string;
  shared_resource_id: string;
  data_source: string;
  simulation_status: string;
  assumption_id: string;
}

export interface ScheduleItem {
  movement_id: string;
  train_id: string;
  train_number: string;
  train_name: string;
  train_category: string;
  priority_weight: number;
  station_id: string;
  service_date: string;
  direction: string;
  scheduled_entry_time: string;
  scheduled_exit_time: string;
  movement_type: string;
  assigned_track_id: string;
  verification_status: string;
  shared_resource_id: string;
  data_source: string;
  simulation_status: string;
  occupancies: Occupancy[];
}

export interface MaintenanceRequest {
  request_id: string;
  station_id: string;
  track_id: string;
  maintenance_date: string;
  maintenance_type: string;
  duration_minutes: number;
  clearance_before_minutes: number;
  clearance_after_minutes: number;
  allow_diversion: boolean;
  diversion_infrastructure_verified: boolean;
  diversion_capacity_verified: boolean;
  diversion_direction_compatible: boolean;
  diversion_operating_permission: boolean;
  status: string;
  selected_window_start: string;
  selected_window_end: string;
  notes: string;
  created_at: string;
}

export interface MaintenanceRequestCreate {
  station_id: string;
  track_id: string;
  maintenance_date: string;
  maintenance_type: string;
  duration_minutes: number;
  clearance_before_minutes: number;
  clearance_after_minutes: number;
  allow_diversion: boolean;
  diversion_infrastructure_verified: boolean;
  diversion_capacity_verified: boolean;
  diversion_direction_compatible: boolean;
  diversion_operating_permission: boolean;
  notes: string;
}

export interface RelevantMovement {
  movement_id: string;
  train_id: string;
  train_number: string;
  train_name: string;
  train_category: string;
  priority_weight: number;
  track_id: string;
  occupancy_start: string;
  occupancy_end: string;
  occupancy_type: string;
  shared_resource_id: string;
  gap_minutes: number;
  simulation_status: string;
}

export interface Recommendation {
  rank: number;
  window_start: string;
  window_end: string;
  duration_minutes: number;
  disruption_score: number;
  feasibility_status: string;
  explanation: string;
  relevant_movements: RelevantMovement[];
  score_breakdown: {
    train_priority_impact_score?: number;
    daytime_peak_penalty?: number;
    shared_resource_proximity_penalty?: number;
    midnight_boundary_penalty?: number;
    diversion_penalty?: number;
    diverted_movements?: string[];
    window_label?: string;
  };
  provenance_warning: string;
}

export interface RejectedWindow {
  window_start: string;
  window_end: string;
  reason_code: string;
  explanation: string;
  conflicting_occupancy_ids: string[];
  conflicting_trains: string[];
}

export interface RecommendationBundle {
  request: MaintenanceRequest;
  has_feasible_window: boolean;
  feasible_count: number;
  status_message: string;
  recommendations: Recommendation[];
  rejected_windows: RejectedWindow[];
  data_provenance_warnings: string[];
  relevant_track_occupancies: Occupancy[];
  decision_support_disclaimer: string;
}

export interface DataQualitySummary {
  warnings: string[];
  counts_by_classification: Record<string, number>;
  missing_occupancy_movements: string[];
  unverified_track_assignments: number;
}

export interface DataSource {
  source_id: string;
  source_name: string;
  classification: string;
  description: string;
  reliability_notes: string;
  last_updated: string;
}

export interface AssumptionsConfig {
  prototype_disclaimer: string;
  planning_horizon: {
    timezone: string;
    start_time: string;
    end_time: string;
    start_minute: number;
    end_minute: number;
    candidate_interval_minutes: number;
  };
  clearance_buffers: {
    default_before_minutes: number;
    default_after_minutes: number;
    min_allowed_minutes: number;
    max_allowed_minutes: number;
  };
  occupancy_estimation: {
    stopping_assumption_id: string;
    stopping_approach_margin_minutes: number;
    stopping_departure_margin_minutes: number;
    passing_assumption_id: string;
    passing_passage_duration_minutes: number;
    shared_resource_assumption_id: string;
    shared_resource_pre_margin_minutes: number;
  };
  priority_weights: Record<string, number>;
  operational_penalties: {
    proximity_window_minutes: number;
    proximity_penalty_per_priority: number;
    daytime_peak_hours: number[];
    daytime_peak_penalty: number;
    shared_resource_near_penalty: number;
    midnight_boundary_penalty: number;
  };
  diversion_policy: {
    allow_diversion_default: boolean;
    diversion_infrastructure_verified: boolean;
    diversion_capacity_verified: boolean;
    diversion_direction_compatible: boolean;
    diversion_operating_permission: boolean;
  };
  provenance_policy: {
    warn_on_classifications: string[];
    reject_on_missing_occupancy: boolean;
  };
}

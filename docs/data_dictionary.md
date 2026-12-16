# Data Dictionary — Railway Maintenance Block Planner

> **Disclaimer**: All train numbers, train movements, physical track assignments, and track occupancy windows in the demonstration dataset are **synthetic** (`SIMULATED` / `ESTIMATED`) and created strictly for college project prototyping. They do **not** represent official Indian Railways operating timetables or interlocking records.

## Provenance Classifications

| Classification | Meaning |
| --- | --- |
| `VERIFIED_OFFICIAL` | Confirmed from authorized railway operational or signalling records. |
| `PUBLIC_REFERENCE` | Publicly known geographical or station reference data (e.g., Yelahanka station name/code). |
| `SIMULATED` | Synthetic demonstration records created for prototype testing. |
| `ESTIMATED` | Derived via configurable estimation models (stopping or passing occupancy). |
| `UNVERIFIED` | Placeholder or unconfirmed assignment/data requiring operational verification. |

---

## Dataset Schemas

### 1. `data/stations.csv`
- `station_id` (string, PK): Unique station identifier (`STN_YNK`).
- `station_code` (string): Railway station code (`YNK`).
- `station_name` (string): Full station name (`Yelahanka Railway Station`).
- `state` (string): State (`Karnataka`).
- `division_zone` (string): Railway zone/division metadata.
- `configuration_type` (string): Arrangement (`DOUBLE_LINE`).
- `latitude` / `longitude` (float): Approximate station coordinates.
- `data_source` (string, FK -> `data_sources.csv`): Source identifier.
- `simulation_status` (enum): Provenance classification.
- `notes` (string): Explanatory notes and disclaimers.

### 2. `data/tracks.csv`
- `track_id` (string, PK): Physical track ID (`TRK_A`, `TRK_B`).
- `station_id` (string, FK -> `stations.csv`): Parent station.
- `track_name` (string): Human-readable physical track label (`Track A`, `Track B`).
- `arrangement` (string): `DOUBLE_LINE`.
- `direction_mode` (string): Direction status; kept explicitly unverified unless confirmed.
- `maintenance_eligible` (boolean): Whether prototype permits maintenance planning (`true` for `TRK_A`, `false` for `TRK_B`).
- `operational_status` (string): `OPERATIONAL`.
- `shared_infrastructure_restrictions` (string): Documented shared crossover/junction/signal constraints.
- `diversion_allowed_default` (boolean): `false` by default; Track A trains are never automatically diverted to Track B.
- `data_source`, `simulation_status`: Provenance metadata.

### 3. `data/trains.csv`
- `train_id` (string, PK): Synthetic train identifier (`TRN_SYN01`..`TRN_SYN17`).
- `train_number` (string): Synthetic train code (`SYN-101`..`SYN-117`).
- `train_name` (string): Synthetic demonstration train name.
- `train_category` (enum): `RAJDHANI_EXPRESS`, `SUPERFAST_EXPRESS`, `EXPRESS`, `PASSENGER_MEMU`, `FREIGHT`, `MAINTENANCE_SPECIAL`.
- `priority_weight` (float): Prototype priority weight (higher = greater operational priority).
- `movement_type` (enum): `STOPPING` or `PASSING`.
- `default_direction` (string): `NORTHBOUND` or `SOUTHBOUND`.
- `data_source`, `simulation_status`: Provenance metadata.

### 4. `data/train_movements.csv`
- `movement_id` (string, PK): Unique movement ID (`MOV_001`..).
- `train_id` (string, FK -> `trains.csv`): Train executing the movement.
- `station_id` (string, FK -> `stations.csv`): Station ID.
- `service_date` (YYYY-MM-DD): Operating date in IST (`Asia/Kolkata`).
- `direction` (string): Movement direction.
- `scheduled_entry_time` (ISO-8601 IST): Scheduled entry/arrival timestamp.
- `scheduled_exit_time` (ISO-8601 IST): Scheduled exit/departure timestamp (may cross midnight into `service_date + 1`).
- `movement_type` (enum): `STOPPING` or `PASSING`.
- `shared_resource_id` (string, nullable): Verified shared infrastructure ID if the movement traverses a shared crossover/junction (`RES_CROSSOVER_NORTH`).
- `data_source`, `simulation_status`: Provenance metadata.

### 5. `data/track_assignments.csv`
- `assignment_id` (string, PK): Assignment record ID.
- `movement_id` (string, FK -> `train_movements.csv`): Movement covered by the assignment.
- `train_id` (string, FK -> `trains.csv`): Train ID.
- `service_date` (YYYY-MM-DD): Service date.
- `track_id` (string, FK -> `tracks.csv`): Assigned physical track (`TRK_A` or `TRK_B`). Note: Physical track IDs are distinct from platform numbers.
- `assignment_source` (string): Source of track assignment.
- `verification_status` (string): Verification state (`UNVERIFIED` in synthetic demo).
- `simulation_status` (enum): Provenance classification.

### 6. `data/track_occupancy.csv`
- `occupancy_id` (string, PK): Unique occupancy interval ID.
- `movement_id` (string, FK -> `train_movements.csv`): Source movement.
- `train_id` (string, FK -> `trains.csv`): Train ID.
- `track_id` (string, FK -> `tracks.csv`): Affected physical track (`TRK_A` or `TRK_B`).
- `occupancy_start` (ISO-8601 IST): Start of physical occupancy window.
- `occupancy_end` (ISO-8601 IST): End of physical occupancy window.
- `occupancy_type` (enum): `STOPPING_MODEL`, `PASSING_MODEL`, or `SHARED_CROSSOVER`.
- `shared_resource_id` (string, nullable): Shared infrastructure resource if applicable.
- `data_source`, `simulation_status`: Provenance classification (`ESTIMATED` / `SIMULATED`).
- `assumption_id` (string): Reference ID in `assumptions.json`.

### 7. `data/maintenance_requests.csv`
- `request_id` (string, PK): Request identifier.
- `station_id`, `track_id`: Target station and physical track.
- `maintenance_date` (YYYY-MM-DD): Requested date.
- `maintenance_type` (string): Work type (e.g., `TRACK_TAMPING`, `OHE_INSPECTION`, `RAIL_GRINDING`, `POINT_MACHINE_SERVICING`).
- `duration_minutes` (int): Required block duration.
- `clearance_before_minutes`, `clearance_after_minutes` (int): Safety clearance buffers.
- `allow_diversion` (bool): Diversion toggle (requires explicit verification flags to activate).
- `status` (enum): `PENDING`, `RECOMMENDED`, `INFEASIBLE`, `APPROVED`.
- `selected_window_start`, `selected_window_end` (ISO-8601 IST, nullable): Selected maintenance window.
- `notes`, `created_at`: Metadata.

### 8. `data/assumptions.json`
Stores configurable planning horizon (`00:00–24:00 IST`), 15-minute candidate interval, clearance buffer defaults/limits, stopping vs. passing occupancy margins, train priority weights, operational disruption penalties, diversion verification flags, and provenance warning policies.

### 9. `data/data_sources.csv`
Master catalog of data sources (`source_id`, `source_name`, `classification`, `description`, `reliability_notes`, `last_updated`).

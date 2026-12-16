# System Architecture — Prototype Railway Maintenance Block Planner

## 1. High-Level Architecture

The application follows a modular 4-layer architecture inside `Railway-Block-Planning/`:

```text
React + TypeScript + Tailwind + Recharts (frontend/)
        │  REST / JSON over Vite proxy (/api -> 127.0.0.1:8000)
        ▼
FastAPI REST API & Pydantic Validation (backend/app/routers/)
        │
        ├──► Occupancy Estimation Engine (backend/app/services/occupancy.py)
        ├──► Google OR-Tools CP-SAT Optimizer (backend/app/services/optimizer.py)
        └──► SQLAlchemy ORM + SQLite Persistence (backend/app/models.py)
                  ▲
                  │ Initial seeding & validation
             CSV / JSON Datasets (data/)
```

## 2. Backend Modules (`backend/app/`)

- `config.py`: Resolves dataset and SQLite database paths and loads default assumptions from `data/assumptions.json`.
- `database.py`: Configures SQLAlchemy engine, session factory, and `get_db()` dependency.
- `models.py`: SQLite ORM tables (`stations`, `tracks`, `trains`, `train_movements`, `track_assignments`, `track_occupancy`, `maintenance_requests`, `maintenance_recommendations`, `system_settings`, `data_sources`).
- `schemas.py`: Pydantic v2 validation schemas enforcing positive durations, valid ISO dates, clearance bounds, and structured recommendation responses.
- `services/data_loader.py`: Validates duplicate IDs, timestamps, and provenance tags via Pandas, then seeds SQLite on startup if empty.
- `services/occupancy.py`: Implements separate configurable **stopping** vs. **passing** occupancy estimation models and detects missing occupancy coverage.
- `services/optimizer.py`: Builds a Google OR-Tools CP-SAT model over 15-minute candidate slots across `00:00–24:00 IST`, enforcing hard track, buffer, shared-resource, midnight-boundary, and diversion constraints, then minimizing disruption score.
- `services/planner_service.py`: Orchestrates database reads, occupancy checks, OR-Tools solving, recommendation persistence, and recomputation.
- `routers/`: Modular API routers (`health.py`, `reference.py`, `maintenance.py`).

## 3. Frontend Modules (`frontend/src/`)

- `api/client.ts`: Typed HTTP client communicating with `/api/*`.
- `components/Layout.tsx`: Control-room navigation shell with persistent decision-support & synthetic-data notice.
- `components/TrackTimeline.tsx`: 24-hour Track A & Track B Gantt timeline displaying train occupancies, shared crossover conflicts, buffer zones, and recommended blocks.
- `components/DisruptionChart.tsx`: Recharts stacked bar chart comparing disruption score components across top feasible recommendations.
- `pages/`: 7 functional control-room views (`DashboardPage`, `NewRequestPage`, `RecommendationsPage`, `ScheduleExplorerPage`, `TrackInfoPage`, `HistoryPage`, `SettingsPage`).

## 4. Extensibility

- **Additional Tracks / Stations**: `stations` and `tracks` tables are normalized by `station_id` and `track_id`, with `maintenance_eligible` controlling which physical tracks accept maintenance blocks.
- **Additional Shared Resources**: `train_movements.shared_resource_id` and `track_occupancy.occupancy_type = SHARED_CROSSOVER` allow modelling arbitrary crossovers, junctions, or interlocking dependencies without hard-coding station geometry.

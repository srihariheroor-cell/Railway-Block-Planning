# AI-Powered Automatic Block Planning to Maximize Asset Availability for Train Operations on Indian Railways (Prototype)

A full-stack decision-support web application built for a college engineering project targeting **Yelahanka Railway Station (`YNK`), Karnataka** (double-line Track A / Track B arrangement, focusing maintenance block optimization on **Track A**).

> **Disclaimer**: This is a decision-support prototype using synthetic (`SIMULATED` / `ESTIMATED`) demonstration schedules and prototype priority weights. It does **not** represent live Indian Railways operational data and does **not** issue autonomous railway block authorizations. Final approval remains with authorized railway officials.

---

## Key Features

- **Google OR-Tools CP-SAT Optimization Engine**: Evaluates 15-minute candidate intervals across `00:00–24:00 IST` and recommends up to the **top 3 feasible maintenance windows** minimizing disruption score—never inventing a window if none is feasible.
- **Hard Operational & Safety Constraints**:
  - Rejects Track A occupancy overlaps and pre/post clearance buffer conflicts.
  - Keeps Track B operational without falsely blocking Track A, while enforcing verified shared-resource conflicts (`RES_CROSSOVER_NORTH`).
  - Handles midnight and date-boundary spillovers (`23:50 -> 00:10`).
  - Never treats missing occupancy data as an empty track.
  - Prohibits automatic Track A $\rightarrow$ Track B diversion unless all explicit infrastructure, capacity, direction, and permission prerequisites are verified.
- **Configurable Occupancy Estimation**: Separate parameterized models for `STOPPING` trains (approach/departure margins) vs. `PASSING` trains (passage-duration model).
- **7-Page Railway Control-Room Frontend**: Dashboard, New Maintenance Request, Maintenance Recommendations (with Recharts disruption breakdown & 24h Track A/B timeline), Train Schedule Explorer, Track Information, Maintenance History, and Settings & Assumptions.

---

## Project Structure

```text
Railway-Block-Planning/
├── backend/          # FastAPI, SQLAlchemy (SQLite), OR-Tools optimizer, Pytest suite
├── frontend/         # React, TypeScript, Vite, Tailwind CSS, Recharts, Vitest suite
├── data/             # Synthetic CSV/JSON datasets + standalone data validator
├── docs/             # Architecture, Data Dictionary, Optimization Math, Assumptions
└── README.md
```

---

## Setup & Execution Instructions (Windows PowerShell)

### 1. Validate Synthetic Datasets
```powershell
cd "Railway-Block-Planning"
python data\validate_data.py
```

### 2. Backend Setup & Run (FastAPI + SQLite + OR-Tools)
```powershell
cd "Railway-Block-Planning\backend"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
API docs will be available at `http://127.0.0.1:8000/docs`.

### 3. Frontend Setup & Run (React + Vite)
> On Windows, if PowerShell execution policy blocks `npm.ps1`, use `npm.cmd`.
```powershell
cd "Railway-Block-Planning\frontend"
npm.cmd install
npm.cmd run dev
```
Open `http://127.0.0.1:5173` in your browser. Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000`.

---

## Demo Scenario for Yelahanka Track A

1. **Feasible Multi-Window Scenario (`2026-12-17`)**:
   - Navigate to **New Maintenance Request** (`STN_YNK`, `TRK_A`, Date `2026-12-17`, Type `TRACK_TAMPING`, Duration `120` min, Buffers `15m / 15m`).
   - Submit to run OR-Tools: returns the top 3 feasible windows (early morning, late evening, and midday prior to the `13:20–13:41` `RES_CROSSOVER_NORTH` shared-resource conflict), while demonstrating that non-shared Track B trains (e.g., `SYN-102`, `SYN-109`) do not block Track A.
2. **Infeasible High-Density Scenario (`2026-12-18`)**:
   - Select Date `2026-12-18` with Duration `120` min (`REQ_HIST_002`).
   - Returns **0 feasible windows** with transparent conflict explanations—confirming the planner never fabricates invalid maintenance blocks.

---

## Running Automated Tests

```powershell
# Backend (22 Pytest tests: API integration, occupancy models, all 12 optimizer constraints + hand-calculated math)
cd "Railway-Block-Planning\backend"
.\.venv\Scripts\python.exe -m pytest -v

# Frontend (Vitest + React Testing Library)
cd "Railway-Block-Planning\frontend"
npm.cmd test
npm.cmd run build
```

---

## Documentation

- [Architecture Documentation](docs/architecture.md)
- [Data Dictionary](docs/data_dictionary.md)
- [Optimization Mathematics](docs/optimization_math.md)
- [Assumptions & Limitations](docs/assumptions_and_limitations.md)

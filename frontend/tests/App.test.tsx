import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DashboardPage } from "../src/pages/DashboardPage";
import { NewRequestPage } from "../src/pages/NewRequestPage";
import { RecommendationsPage } from "../src/pages/RecommendationsPage";
import { ScheduleExplorerPage } from "../src/pages/ScheduleExplorerPage";
import { TrackInfoPage } from "../src/pages/TrackInfoPage";
import { HistoryPage } from "../src/pages/HistoryPage";
import { SettingsPage } from "../src/pages/SettingsPage";
import { Layout } from "../src/components/Layout";

const mockStation = {
  station_id: "STN_YNK",
  station_code: "YNK",
  station_name: "Yelahanka Railway Station",
  state: "Karnataka",
  division_zone: "South Western Railway",
  configuration_type: "DOUBLE_LINE",
  latitude: 13.1007,
  longitude: 77.5963,
  data_source: "SRC_PUB_REF_YNK",
  simulation_status: "PUBLIC_REFERENCE",
  notes: "Prototype demo",
};

const mockTracks = [
  {
    track_id: "TRK_A",
    station_id: "STN_YNK",
    track_name: "Track A",
    arrangement: "DOUBLE_LINE",
    direction_mode: "UNVERIFIED_SYNTHETIC_DIR_A",
    maintenance_eligible: true,
    operational_status: "OPERATIONAL",
    shared_infrastructure_restrictions: "RES_CROSSOVER_NORTH",
    diversion_allowed_default: false,
    data_source: "SRC_SYN_PROTO",
    simulation_status: "SIMULATED",
  },
  {
    track_id: "TRK_B",
    station_id: "STN_YNK",
    track_name: "Track B",
    arrangement: "DOUBLE_LINE",
    direction_mode: "UNVERIFIED_SYNTHETIC_DIR_B",
    maintenance_eligible: false,
    operational_status: "OPERATIONAL",
    shared_infrastructure_restrictions: "RES_CROSSOVER_NORTH",
    diversion_allowed_default: false,
    data_source: "SRC_SYN_PROTO",
    simulation_status: "SIMULATED",
  },
];

const mockSchedule = [
  {
    movement_id: "MOV_001",
    train_id: "TRN_SYN01",
    train_number: "SYN-101",
    train_name: "Yelahanka Demo Superfast 1",
    train_category: "SUPERFAST_EXPRESS",
    priority_weight: 9,
    station_id: "STN_YNK",
    service_date: "2026-12-17",
    direction: "NORTHBOUND",
    scheduled_entry_time: "2026-12-17T00:10:00+05:30",
    scheduled_exit_time: "2026-12-17T00:16:00+05:30",
    movement_type: "PASSING",
    assigned_track_id: "TRK_A",
    verification_status: "UNVERIFIED",
    shared_resource_id: "",
    data_source: "SRC_SYN_PROTO",
    simulation_status: "SIMULATED",
    occupancies: [
      {
        occupancy_id: "OCC_001",
        movement_id: "MOV_001",
        train_id: "TRN_SYN01",
        track_id: "TRK_A",
        occupancy_start: "2026-12-17T00:10:00+05:30",
        occupancy_end: "2026-12-17T00:16:00+05:30",
        occupancy_type: "PASSING_MODEL",
        shared_resource_id: "",
        data_source: "SRC_EST_OCC_MODEL",
        simulation_status: "ESTIMATED",
        assumption_id: "ASM_PASS_STD_V1",
      },
    ],
  },
];

const mockRequest = {
  request_id: "REQ_DEMO_001",
  station_id: "STN_YNK",
  track_id: "TRK_A",
  maintenance_date: "2026-12-17",
  maintenance_type: "TRACK_TAMPING",
  duration_minutes: 120,
  clearance_before_minutes: 15,
  clearance_after_minutes: 15,
  allow_diversion: false,
  diversion_infrastructure_verified: false,
  diversion_capacity_verified: false,
  diversion_direction_compatible: false,
  diversion_operating_permission: false,
  status: "RECOMMENDED",
  selected_window_start: "",
  selected_window_end: "",
  notes: "Demo notes",
  created_at: "2026-12-16T10:00:00Z",
};

const mockBundle = {
  request: mockRequest,
  has_feasible_window: true,
  feasible_count: 5,
  status_message: "Recommended top 3 feasible maintenance windows.",
  recommendations: [
    {
      rank: 1,
      window_start: "2026-12-17T02:00:00+05:30",
      window_end: "2026-12-17T04:00:00+05:30",
      duration_minutes: 120,
      disruption_score: 0.0,
      feasibility_status: "FEASIBLE",
      explanation: "Clear overnight Track A window.",
      relevant_movements: [],
      score_breakdown: {
        train_priority_impact_score: 0,
        daytime_peak_penalty: 0,
        shared_resource_proximity_penalty: 0,
      },
      provenance_warning: "Simulated data",
    },
  ],
  rejected_windows: [
    {
      window_start: "2026-12-17T06:00:00+05:30",
      window_end: "2026-12-17T08:00:00+05:30",
      reason_code: "TRACK_OCCUPANCY_CONFLICT",
      explanation: "Conflicts with SYN-104",
      conflicting_occupancy_ids: ["OCC_004"],
      conflicting_trains: ["SYN-104 (MOV_004)"],
    },
  ],
  data_provenance_warnings: ["Recommendations rely on SIMULATED demonstration data."],
  relevant_track_occupancies: [],
  decision_support_disclaimer: "Decision-support prototype only.",
};

const mockAssumptions = {
  prototype_disclaimer: "Prototype only",
  planning_horizon: {
    timezone: "Asia/Kolkata",
    start_time: "00:00",
    end_time: "24:00",
    start_minute: 0,
    end_minute: 1440,
    candidate_interval_minutes: 15,
  },
  clearance_buffers: {
    default_before_minutes: 15,
    default_after_minutes: 15,
    min_allowed_minutes: 5,
    max_allowed_minutes: 60,
  },
  occupancy_estimation: {
    stopping_assumption_id: "ASM_STOP_STD_V1",
    stopping_approach_margin_minutes: 5,
    stopping_departure_margin_minutes: 3,
    passing_assumption_id: "ASM_PASS_STD_V1",
    passing_passage_duration_minutes: 6,
    shared_resource_assumption_id: "ASM_SHARED_RES_V1",
    shared_resource_pre_margin_minutes: 5,
  },
  priority_weights: { EXPRESS: 7, FREIGHT: 3 },
  operational_penalties: {
    proximity_window_minutes: 60,
    proximity_penalty_per_priority: 1.5,
    daytime_peak_hours: [7, 8],
    daytime_peak_penalty: 25,
    shared_resource_near_penalty: 12,
    midnight_boundary_penalty: 5,
  },
  diversion_policy: {
    allow_diversion_default: false,
    diversion_infrastructure_verified: false,
    diversion_capacity_verified: false,
    diversion_direction_compatible: false,
    diversion_operating_permission: false,
  },
  provenance_policy: {
    warn_on_classifications: ["SIMULATED", "ESTIMATED"],
    reject_on_missing_occupancy: true,
  },
};

describe("Railway Maintenance Block Planner Frontend (All 7 Pages)", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    globalThis.fetch = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      const method = init?.method ?? "GET";
      if (url.includes("/api/stations")) {
        return Promise.resolve(new Response(JSON.stringify([mockStation]), { status: 200 }));
      }
      if (url.includes("/api/tracks")) {
        return Promise.resolve(new Response(JSON.stringify(mockTracks), { status: 200 }));
      }
      if (url.includes("/api/schedules")) {
        return Promise.resolve(new Response(JSON.stringify(mockSchedule), { status: 200 }));
      }
      if (url.includes("/api/data-quality")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              warnings: ["Prototype dataset uses SIMULATED train schedules."],
              counts_by_classification: { SIMULATED: 10 },
              missing_occupancy_movements: [],
              unverified_track_assignments: 17,
            }),
            { status: 200 }
          )
        );
      }
      if (url.includes("/api/data-sources")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                source_id: "SRC_SYN_PROTO",
                source_name: "Prototype Synthetic Generator",
                classification: "SIMULATED",
                description: "Synthetic demo",
                reliability_notes: "Not official",
                last_updated: "2026-12-16",
              },
            ]),
            { status: 200 }
          )
        );
      }
      if (url.endsWith("/api/maintenance-requests") && method === "POST") {
        return Promise.resolve(new Response(JSON.stringify(mockRequest), { status: 201 }));
      }
      if (url.includes("/api/maintenance-requests")) {
        return Promise.resolve(new Response(JSON.stringify([mockRequest]), { status: 200 }));
      }
      if (url.includes("/api/recommendations/")) {
        return Promise.resolve(new Response(JSON.stringify(mockBundle), { status: 200 }));
      }
      if (url.includes("/api/settings")) {
        return Promise.resolve(
          new Response(JSON.stringify({ assumptions: mockAssumptions }), { status: 200 })
        );
      }
      return Promise.resolve(new Response(JSON.stringify({}), { status: 200 }));
    }) as unknown as typeof fetch;
  });

  it("renders Dashboard with Yelahanka station info, provenance warnings, and recommendations", async () => {
    render(
      <MemoryRouter>
        <Layout>
          <DashboardPage />
        </Layout>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Yelahanka Railway Station \(YNK\)/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Data-Quality & Provenance Warnings/i)).toBeInTheDocument();
    expect(screen.getByText(/Clear overnight Track A window/i)).toBeInTheDocument();
  });

  it("submits New Maintenance Request and navigates to Recommendations", async () => {
    render(
      <MemoryRouter initialEntries={["/new-request"]}>
        <Routes>
          <Route path="/new-request" element={<NewRequestPage />} />
          <Route path="/recommendations" element={<RecommendationsPage />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Create Request & Generate Recommendations/i)).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: /Create Request & Generate Recommendations/i }));

    await waitFor(() => {
      expect(screen.getByText(/Option #1/i)).toBeInTheDocument();
    });
  });

  it("renders Recommendations page with feasible options and rejected window reasons", async () => {
    render(
      <MemoryRouter initialEntries={["/recommendations?requestId=REQ_DEMO_001"]}>
        <Routes>
          <Route path="/recommendations" element={<RecommendationsPage />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Option #1/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/TRACK_OCCUPANCY_CONFLICT/i)).toBeInTheDocument();
  });

  it("renders Train Schedule Explorer and filters by train search", async () => {
    render(
      <MemoryRouter>
        <ScheduleExplorerPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/SYN-101/i)).toBeInTheDocument();
    });
    fireEvent.change(screen.getByPlaceholderText(/Search train number or name/i), {
      target: { value: "NONEXISTENT" },
    });
    expect(screen.getByText(/No matching train movements found/i)).toBeInTheDocument();
  });

  it("renders Track Information, Maintenance History, and Settings & Assumptions", async () => {
    const { unmount } = render(
      <MemoryRouter>
        <TrackInfoPage />
      </MemoryRouter>
    );
    await waitFor(() => {
      expect(screen.getByText(/Track A \(TRK_A\)/i)).toBeInTheDocument();
    });
    unmount();

    const hist = render(
      <MemoryRouter>
        <HistoryPage />
      </MemoryRouter>
    );
    await waitFor(() => {
      expect(screen.getByText(/REQ_DEMO_001/i)).toBeInTheDocument();
    });
    hist.unmount();

    render(
      <MemoryRouter>
        <SettingsPage />
      </MemoryRouter>
    );
    await waitFor(() => {
      expect(screen.getByText(/Occupancy Estimation Models/i)).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: /^Save Settings$/i }));
    await waitFor(() => {
      expect(screen.getByText(/Settings and optimization assumptions saved/i)).toBeInTheDocument();
    });
  });
});

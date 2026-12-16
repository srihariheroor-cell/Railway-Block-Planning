import type {
  AssumptionsConfig,
  DataQualitySummary,
  DataSource,
  MaintenanceRequest,
  MaintenanceRequestCreate,
  RecommendationBundle,
  ScheduleItem,
  Station,
  Track,
  Train,
} from "../types";

const API_BASE = "/api";

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    let message = `HTTP ${response.status}`;
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") {
        message = body.detail;
      } else if (Array.isArray(body?.detail)) {
        message = body.detail.map((d: { msg?: string }) => d.msg ?? JSON.stringify(d)).join("; ");
      }
    } catch {
      // Keep default HTTP message
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export const api = {
  getHealth: () =>
    requestJson<{ status: string; service: string; database_connected: boolean; prototype_notice: string }>(
      "/health"
    ),
  getStations: () => requestJson<Station[]>("/stations"),
  getTracks: (stationId?: string) =>
    requestJson<Track[]>(stationId ? `/tracks?station_id=${encodeURIComponent(stationId)}` : "/tracks"),
  getTrains: () => requestJson<Train[]>("/trains"),
  getSchedules: (params?: { service_date?: string; track_id?: string; station_id?: string }) => {
    const sp = new URLSearchParams();
    if (params?.service_date) sp.set("service_date", params.service_date);
    if (params?.track_id) sp.set("track_id", params.track_id);
    if (params?.station_id) sp.set("station_id", params.station_id);
    const qs = sp.toString();
    return requestJson<ScheduleItem[]>(qs ? `/schedules?${qs}` : "/schedules");
  },
  getDataQuality: (serviceDate?: string) =>
    requestJson<DataQualitySummary>(
      serviceDate ? `/data-quality?service_date=${encodeURIComponent(serviceDate)}` : "/data-quality"
    ),
  getDataSources: () => requestJson<DataSource[]>("/data-sources"),
  getMaintenanceRequests: () => requestJson<MaintenanceRequest[]>("/maintenance-requests"),
  getMaintenanceRequest: (id: string) => requestJson<MaintenanceRequest>(`/maintenance-requests/${id}`),
  createMaintenanceRequest: (payload: MaintenanceRequestCreate) =>
    requestJson<MaintenanceRequest>("/maintenance-requests", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  selectMaintenanceWindow: (requestId: string, windowStart: string, windowEnd: string) =>
    requestJson<MaintenanceRequest>(`/maintenance-requests/${requestId}/select-window`, {
      method: "POST",
      body: JSON.stringify({ window_start: windowStart, window_end: windowEnd }),
    }),
  getRecommendations: (requestId: string) =>
    requestJson<RecommendationBundle>(`/recommendations/${requestId}`),
  generateRecommendations: (requestId: string) =>
    requestJson<RecommendationBundle>(`/recommendations/${requestId}/generate`, {
      method: "POST",
    }),
  getSettings: () => requestJson<{ assumptions: AssumptionsConfig; updated_at?: string }>("/settings"),
  updateSettings: (assumptions: AssumptionsConfig) =>
    requestJson<{ assumptions: AssumptionsConfig; updated_at?: string }>("/settings", {
      method: "PUT",
      body: JSON.stringify({ assumptions }),
    }),
  recomputeOccupancy: () =>
    requestJson<{ status: string; occupancy_records_created: number }>("/occupancy/recompute", {
      method: "POST",
    }),
};

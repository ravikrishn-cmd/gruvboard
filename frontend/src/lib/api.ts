import type {
  AppStatus,
  DashboardConfig,
  HealthRecord,
  ServiceAction,
  ServiceActionResponse,
} from "@/types/app";
import type { SystemMetrics } from "@/types/system";

const BASE = "/api";

async function fetchJSON<T>(url: string): Promise<T> {
  const response = await fetch(`${BASE}${url}`);
  if (!response.ok) {
    throw new Error(`API error: ${response.status} ${response.statusText}`);
  }
  return response.json();
}

async function postJSON<T>(url: string): Promise<T> {
  const response = await fetch(`${BASE}${url}`, {
    method: "POST",
    // The server requires this header; other websites cannot send it.
    headers: { "X-GruvBoard": "1" },
  });
  if (!response.ok) {
    throw new Error(`API error: ${response.status} ${response.statusText}`);
  }
  return response.json();
}

export const api = {
  getConfig: () => fetchJSON<DashboardConfig>("/config"),
  getApps: () => fetchJSON<AppStatus[]>("/apps"),
  getAppHistory: (id: string, limit = 100) =>
    fetchJSON<HealthRecord[]>(`/apps/${id}/history?limit=${limit}`),
  getAppMetrics: (id: string) => fetchJSON<Record<string, unknown>>(`/apps/${id}/metrics`),
  getSystemMetrics: () => fetchJSON<SystemMetrics>("/system"),
  /** Throws with the server's reason when systemd or polkit refuses the action. */
  controlService: async (unit: string, action: ServiceAction) => {
    const result = await postJSON<ServiceActionResponse>(`/services/${unit}/${action}`);
    if (!result.success) throw new Error(result.message);
  },
};

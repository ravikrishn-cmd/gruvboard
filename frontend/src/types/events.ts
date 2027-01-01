import type { HealthStatus } from "./app";
import type { SystemMetrics } from "./system";

export interface SSEServiceStateChange {
  unit: string;
  active_state: string;
  sub_state: string;
}

export interface SSEEvents {
  health_update: HealthStatus;
  metrics_update: SystemMetrics;
  service_state_change: SSEServiceStateChange;
}

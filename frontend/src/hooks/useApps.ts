import { useState, useCallback } from "react";
import { api } from "@/lib/api";
import type { DashboardConfig, AppStatus, HealthStatus } from "@/types/app";
import type { SSEServiceStateChange } from "@/types/events";

export function useApps() {
  const [config, setConfig] = useState<DashboardConfig | null>(null);
  const [apps, setApps] = useState<AppStatus[]>([]);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const [cfg, appList] = await Promise.all([api.getConfig(), api.getApps()]);
      setConfig(cfg);
      setApps(appList);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }, []);

  const handleHealthUpdate = useCallback((health: HealthStatus) => {
    setApps((prev) => prev.map((app) => (app.app_id === health.app_id ? { ...app, health } : app)));
  }, []);

  const handleServiceStateChange = useCallback((data: SSEServiceStateChange) => {
    setApps((prev) =>
      prev.map((app) =>
        app.systemd?.unit === data.unit
          ? {
              ...app,
              systemd: {
                ...app.systemd,
                active_state: data.active_state,
                sub_state: data.sub_state,
              },
            }
          : app
      )
    );
  }, []);

  return { config, apps, error, refresh, handleHealthUpdate, handleServiceStateChange };
}

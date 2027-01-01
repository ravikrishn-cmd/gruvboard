import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import type { HealthRecord } from "@/types/app";

/** Health history of one app, refetched whenever `checkedAt` shows a newer check. */
export function useAppHistory(appId: string, checkedAt: string | null, limit = 100) {
  const [history, setHistory] = useState<HealthRecord[]>([]);

  useEffect(() => {
    let cancelled = false;
    api
      .getAppHistory(appId, limit)
      .then((records) => {
        if (!cancelled) setHistory(records);
      })
      .catch((error) => console.error("Could not load history", error));
    return () => {
      cancelled = true;
    };
  }, [appId, checkedAt, limit]);

  return history;
}

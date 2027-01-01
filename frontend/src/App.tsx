import { lazy, Suspense, useState } from "react";
import { Header } from "@/components/layout/Header";
import { SystemBar } from "@/components/layout/SystemBar";
import { Sidebar } from "@/components/layout/Sidebar";
import { AppGrid } from "@/components/dashboard/AppGrid";
import { Button } from "@/components/ui/button";
import { useApps } from "@/hooks/useApps";
import { api } from "@/lib/api";
import { useEventStream } from "@/lib/sse";
import type { SystemMetrics } from "@/types/system";

// Brings in the chart library, so load it when the first drawer opens.
const AppDrawer = lazy(() => import("@/components/drilldown/AppDrawer"));

export default function App() {
  const { config, apps, error, refresh, handleHealthUpdate, handleServiceStateChange } = useApps();
  const [metrics, setMetrics] = useState<SystemMetrics | null>(null);

  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [drawerAppId, setDrawerAppId] = useState<string | null>(null);

  const connection = useEventStream({
    onConnect: () => {
      refresh();
      // Later values are pushed; this only avoids an empty bar until the first push.
      api.getSystemMetrics().then(setMetrics).catch(console.error);
    },
    health_update: handleHealthUpdate,
    metrics_update: setMetrics,
    service_state_change: handleServiceStateChange,
  });

  const drawerApp = apps.find((a) => a.app_id === drawerAppId);
  const drawerAppConfig = config?.apps.find((a) => a.id === drawerAppId);

  if (!config) {
    return (
      <div className="h-screen bg-grv-bg flex items-center justify-center">
        <div className="text-center" role="status">
          {error ? (
            <>
              <p className="text-grv-red text-lg mb-2">Failed to load dashboard</p>
              <p className="text-grv-fg3 text-sm font-mono mb-4">{error}</p>
              <Button variant="secondary" onClick={refresh}>
                Retry
              </Button>
            </>
          ) : (
            <p className="text-grv-fg2 text-lg">
              {connection === "disconnected"
                ? "GruvBoard is not responding. Retrying..."
                : "Loading GruvBoard..."}
            </p>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="h-screen bg-grv-bg flex flex-col overflow-hidden">
      {connection === "disconnected" && (
        <div role="alert" className="bg-grv-yellow text-grv-bg text-sm text-center py-1">
          Connection lost. The values below may be out of date. Reconnecting...
        </div>
      )}
      <SystemBar metrics={metrics} />
      <Header title={config.title} metrics={metrics} />
      <div className="flex flex-1 overflow-hidden">
        <Sidebar
          categories={config.categories}
          selectedCategory={selectedCategory}
          onCategorySelect={setSelectedCategory}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
        />
        <main className="flex-1 overflow-y-auto">
          <AppGrid
            apps={apps}
            categories={config.categories}
            selectedCategory={selectedCategory}
            searchQuery={searchQuery}
            onAppClick={setDrawerAppId}
          />
        </main>
      </div>

      {drawerApp && drawerAppConfig && (
        <Suspense>
          <AppDrawer
            key={drawerApp.app_id}
            app={drawerApp}
            appConfig={drawerAppConfig}
            controlsEnabled={config.controls_enabled}
            onClose={() => setDrawerAppId(null)}
          />
        </Suspense>
      )}
    </div>
  );
}

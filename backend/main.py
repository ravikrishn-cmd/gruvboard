from __future__ import annotations

import asyncio
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.config import load_config
from backend.db import Database
from backend.models.schemas import HealthStatus, SSEServiceStateChange
from backend.paths import config_path, db_path
from backend.routers.apps import create_apps_router
from backend.routers.events import create_events_router
from backend.routers.services import create_services_router
from backend.routers.system import router as system_router
from backend.security import RequestGuard
from backend.services.health_checker import check_all_apps
from backend.services.metrics_collector import collect_system_metrics
from backend.services.systemd_monitor import SystemdMonitor
from backend.utils.sse import EventBus

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

METRICS_PUSH_SECONDS = 5
METRICS_SAVE_SECONDS = 60


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup ---
    logger.info("Loading config from %s", config_path())
    config = load_config(config_path())
    app.state.allowed_hosts = config.dashboard.allowed_hosts

    db = Database(db_path())
    await db.initialize()

    systemd = SystemdMonitor()
    await systemd.connect()

    event_bus = EventBus()
    http_client = httpx.AsyncClient()
    insecure_client = httpx.AsyncClient(verify=False)
    health_cache: dict[str, HealthStatus] = {}

    # Register routers (must happen before static mount)
    app.include_router(system_router)
    app.include_router(create_apps_router(config, db, systemd, health_cache, http_client))
    app.include_router(create_services_router(config, systemd))
    app.include_router(create_events_router(event_bus))

    # Mount static files after routers so /api/* routes take priority
    static_dir = Path(__file__).parent / "static"
    if static_dir.exists():
        app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")

    # Background tasks
    async def health_check_loop():
        while True:
            try:
                results = await check_all_apps(config.apps, http_client, insecure_client)
                for result in results:
                    health_cache[result.app_id] = result
                    event_bus.publish("health_update", result)
                await db.insert_health_results(results)
            except Exception as e:
                logger.error("Health check error: %s", e)
            await asyncio.sleep(config.dashboard.poll_interval_seconds)

    async def metrics_push_loop():
        next_save = 0.0
        while True:
            try:
                save_due = time.monotonic() >= next_save
                if save_due or event_bus.subscriber_count:
                    metrics = await collect_system_metrics()
                    event_bus.publish("metrics_update", metrics)
                    if save_due:
                        next_save = time.monotonic() + METRICS_SAVE_SECONDS
                        await db.insert_system_metrics(
                            cpu_percent=metrics.cpu_percent,
                            memory_percent=metrics.memory_percent,
                            disk_percent=max((d.percent for d in metrics.disks), default=0.0),
                            net_sent_bytes=metrics.net_sent_bytes,
                            net_recv_bytes=metrics.net_recv_bytes,
                        )
            except Exception as e:
                logger.error("Metrics collection error: %s", e)
            await asyncio.sleep(METRICS_PUSH_SECONDS)

    async def cleanup_loop():
        while True:
            try:
                deleted = await db.cleanup_old_records(config.dashboard.metrics_history_days)
                if deleted > 0:
                    logger.info("Cleaned up %d old records", deleted)
            except Exception as e:
                logger.error("Cleanup error: %s", e)
            await asyncio.sleep(3600)  # hourly

    # Subscribe to systemd state changes
    def on_state_change(unit: str, active: str, sub: str):
        event_bus.publish(
            "service_state_change",
            SSEServiceStateChange(unit=unit, active_state=active, sub_state=sub),
        )

    systemd.on_state_change(on_state_change)
    unit_names = [app.systemd_unit for app in config.apps if app.systemd_unit]
    await systemd.subscribe_unit_changes(unit_names)

    tasks = [
        asyncio.create_task(health_check_loop()),
        asyncio.create_task(metrics_push_loop()),
        asyncio.create_task(cleanup_loop()),
    ]

    logger.info("GruvBoard started — monitoring %d apps", len(config.apps))

    yield

    # --- Shutdown ---
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    await http_client.aclose()
    await insecure_client.aclose()
    await systemd.disconnect()
    await db.close()
    logger.info("GruvBoard shut down")


app = FastAPI(title="GruvBoard", lifespan=lifespan)
app.add_middleware(RequestGuard)

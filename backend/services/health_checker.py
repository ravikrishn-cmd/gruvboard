from __future__ import annotations

import asyncio
import logging
import subprocess
import time
from datetime import datetime, timezone

import httpx

from backend.config import AppConfig
from backend.models.schemas import HealthStatus

logger = logging.getLogger(__name__)

DEGRADED_THRESHOLD_MS = 2000
UNHEALTHY_THRESHOLD_MS = 5000
MAX_CONCURRENT_CHECKS = 8


async def get_container_states() -> dict[str, str] | None:
    """Read one Docker snapshot per poll, without passing user input to the CLI."""
    try:
        result = await asyncio.to_thread(
            subprocess.run,
            ["docker", "ps", "-a", "--format", "{{.Names}} {{.State}} {{.HealthStatus}}"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
        states = {}
        for line in result.stdout.splitlines():
            name, state, health = line.split()
            states[name] = health if state == "running" and health != "none" else state
        return states
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        logger.warning("Cannot read Docker status: %s", exc)
        return None


def determine_health_status(status_code: int, expected_status: int, response_time_ms: int) -> str:
    if status_code != expected_status:
        return "unhealthy"
    if response_time_ms >= UNHEALTHY_THRESHOLD_MS:
        return "unhealthy"
    if response_time_ms >= DEGRADED_THRESHOLD_MS:
        return "degraded"
    return "healthy"


async def check_app_health(
    app: AppConfig,
    client: httpx.AsyncClient,
    insecure_client: httpx.AsyncClient | None = None,
    container_states: dict[str, str] | None = None,
) -> HealthStatus:
    now = datetime.now(timezone.utc).isoformat()
    docker_only = app.health_method == "DOCKER"
    if docker_only and (not app.docker_containers or container_states is None):
        return HealthStatus(
            app_id=app.id,
            status="unknown",
            checked_at=now,
            error_message="Docker status unavailable",
        )
    if container_states is not None:
        for name in app.docker_containers:
            state = container_states.get(name, "missing")
            if state == "healthy" or (state == "running" and not docker_only):
                continue
            reason = f"{name} has no health check" if state == "running" else f"{name} is {state}"
            return HealthStatus(
                app_id=app.id,
                status="degraded" if state in ("starting", "running") else "unhealthy",
                error_message=reason,
                checked_at=now,
            )
        if docker_only:
            return HealthStatus(app_id=app.id, status="healthy", checked_at=now)

    try:
        start = time.monotonic()
        base_url = app.effective_health_url
        use_client = insecure_client if (not app.verify_ssl and insecure_client) else client
        response = await use_client.request(
            method=app.health_method,
            url=f"{base_url}{app.health_endpoint}",
            timeout=10.0,
        )
        elapsed_ms = int((time.monotonic() - start) * 1000)

        status = determine_health_status(
            status_code=response.status_code,
            expected_status=app.expected_status,
            response_time_ms=elapsed_ms,
        )

        unavailable = bool(app.docker_containers) and container_states is None
        return HealthStatus(
            app_id=app.id,
            status="degraded" if unavailable and status == "healthy" else status,
            error_message="Docker status unavailable" if unavailable else None,
            response_time_ms=elapsed_ms,
            status_code=response.status_code,
            checked_at=now,
        )
    except Exception as e:
        logger.warning("Health check failed for %s: %s", app.id, e)
        return HealthStatus(
            app_id=app.id,
            status="unhealthy",
            error_message=str(e) or type(e).__name__,  # httpx timeouts have no text
            checked_at=now,
        )


async def check_all_apps(
    apps: list[AppConfig],
    client: httpx.AsyncClient,
    insecure_client: httpx.AsyncClient | None = None,
) -> list[HealthStatus]:
    """Check every app once, so that one slow app does not delay the others."""
    monitor_docker = any(app.docker_containers for app in apps)
    states = await get_container_states() if monitor_docker else None
    limit = asyncio.Semaphore(MAX_CONCURRENT_CHECKS)

    async def check(app: AppConfig) -> HealthStatus:
        async with limit:
            return await check_app_health(app, client, insecure_client, states)

    return await asyncio.gather(*(check(app) for app in apps))

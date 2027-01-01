import asyncio
import subprocess
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.config import AppConfig
from backend.services.health_checker import (
    check_all_apps,
    check_app_health,
    determine_health_status,
    get_container_states,
)


@pytest.fixture
def app_config() -> AppConfig:
    return AppConfig(
        id="test",
        name="Test",
        url="http://localhost:8080",
        health_endpoint="/health",
        health_method="GET",
        expected_status=200,
        systemd_unit="test.service",
    )


def test_determine_health_status_healthy():
    status = determine_health_status(status_code=200, expected_status=200, response_time_ms=100)
    assert status == "healthy"


def test_determine_health_status_degraded():
    status = determine_health_status(status_code=200, expected_status=200, response_time_ms=3000)
    assert status == "degraded"


def test_determine_health_status_unhealthy_wrong_status():
    status = determine_health_status(status_code=500, expected_status=200, response_time_ms=100)
    assert status == "unhealthy"


def test_determine_health_status_unhealthy_timeout():
    status = determine_health_status(status_code=200, expected_status=200, response_time_ms=6000)
    assert status == "unhealthy"


async def test_check_app_health_success(app_config: AppConfig):
    mock_response = MagicMock()
    mock_response.status_code = 200

    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=mock_response)

    result = await check_app_health(app_config, mock_client)
    assert result.status in ("healthy", "degraded")
    assert result.status_code == 200
    assert result.app_id == "test"


async def test_check_app_health_failure(app_config: AppConfig):
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(side_effect=Exception("Connection refused"))

    result = await check_app_health(app_config, mock_client)
    assert result.status == "unhealthy"
    assert result.error_message is not None
    assert "Connection refused" in result.error_message


@pytest.mark.parametrize(
    ("states", "expected"),
    [
        ({"web": "running"}, "unhealthy"),
        ({"web": "running", "cache": "exited"}, "unhealthy"),
        ({"web": "running", "cache": "unhealthy"}, "unhealthy"),
        ({"web": "running", "cache": "starting"}, "degraded"),
    ],
)
async def test_docker_dependency_failure(app_config, states, expected):
    app_config.docker_containers = ["web", "cache"]
    client = AsyncMock()
    result = await check_app_health(app_config, client, container_states=states)
    assert result.status == expected
    assert "cache" in result.error_message
    client.request.assert_not_awaited()


@pytest.mark.parametrize(
    ("states", "code", "expected"),
    [
        ({"web": "running"}, 200, "healthy"),
        ({"web": "healthy"}, 503, "unhealthy"),
        (None, 200, "degraded"),
        (None, 503, "unhealthy"),
    ],
)
async def test_docker_and_http_health(app_config, states, code, expected):
    app_config.docker_containers = ["web"]
    client = AsyncMock()
    client.request.return_value.status_code = code
    result = await check_app_health(app_config, client, container_states=states)
    assert result.status == expected
    assert result.status_code == code


@pytest.mark.parametrize(
    ("states", "expected"),
    [({"db": "healthy"}, "healthy"), ({"db": "running"}, "degraded"), (None, "unknown")],
)
async def test_docker_only_requires_healthcheck(app_config, states, expected):
    app_config.docker_containers = ["db"]
    app_config.health_method = "DOCKER"
    client = AsyncMock()
    result = await check_app_health(app_config, client, container_states=states)
    assert result.status == expected
    assert result.status_code is None
    client.request.assert_not_awaited()


async def test_docker_snapshot_preserves_stopped_state():
    with patch("backend.services.health_checker.subprocess.run") as run:
        run.return_value.stdout = "web running none\ndb running healthy\nold exited healthy\n"
        assert await get_container_states() == {"web": "running", "db": "healthy", "old": "exited"}
        run.assert_called_once()


async def test_docker_timeout_is_distinct_from_no_containers():
    with patch("backend.services.health_checker.subprocess.run") as run:
        run.side_effect = subprocess.TimeoutExpired("docker", 5)
        assert await get_container_states() is None


async def test_slow_app_does_not_block_others():
    """All requests must be in flight together, or the barrier never opens."""
    barrier = asyncio.Barrier(3)

    async def request(**_kwargs):
        await asyncio.wait_for(barrier.wait(), timeout=2)
        return MagicMock(status_code=200)

    apps = [AppConfig(id=str(i), name="x", url="http://x") for i in range(3)]
    results = await check_all_apps(apps, MagicMock(request=request))
    assert [(r.app_id, r.status) for r in results] == [(str(i), "healthy") for i in range(3)]

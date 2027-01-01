from unittest.mock import AsyncMock, MagicMock

import pytest
from dbus_next import MessageFlag, Variant

from backend.services.systemd_monitor import ServiceActionError, SystemdMonitor


@pytest.fixture
def changes() -> list[tuple[str, str, str]]:
    return []


@pytest.fixture
def handler(changes):
    monitor = SystemdMonitor()
    monitor.on_state_change(lambda *args: changes.append(args))
    return monitor._make_change_handler("a.service", "active", "running")


def test_signal_reports_new_state(handler, changes):
    signal = {"ActiveState": Variant("s", "failed"), "SubState": Variant("s", "failed")}
    handler("org.freedesktop.systemd1.Unit", signal, [])
    assert changes == [("a.service", "failed", "failed")]


def test_partial_signal_keeps_other_state(handler, changes):
    handler("org.freedesktop.systemd1.Unit", {"SubState": Variant("s", "reload")}, [])
    assert changes == [("a.service", "active", "reload")]


def test_unrelated_or_unchanged_signal_is_ignored(handler, changes):
    handler("org.freedesktop.systemd1.Service", {"MainPID": Variant("u", 1)}, [])
    handler("org.freedesktop.systemd1.Unit", {"ActiveState": Variant("s", "active")}, [])
    assert changes == []


async def test_control_unit_allows_password_prompt():
    monitor = SystemdMonitor()
    monitor._available = True
    monitor._manager = MagicMock(call_restart_unit=AsyncMock())
    await monitor.control_unit("a.service", "restart")
    monitor._manager.call_restart_unit.assert_awaited_once_with(
        "a.service", "replace", flags=MessageFlag.ALLOW_INTERACTIVE_AUTHORIZATION
    )


async def test_control_unit_reports_reason():
    monitor = SystemdMonitor()
    monitor._available = True
    monitor._manager = MagicMock(call_stop_unit=AsyncMock(side_effect=Exception("Access denied")))
    with pytest.raises(ServiceActionError, match="Access denied"):
        await monitor.control_unit("a.service", "stop")

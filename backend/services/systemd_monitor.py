from __future__ import annotations

import logging
from typing import Callable, Literal

from dbus_next import BusType, MessageFlag, Variant
from dbus_next.aio import MessageBus
from dbus_next.aio.proxy_object import ProxyObject

from backend.models.schemas import SystemdUnitStatus

logger = logging.getLogger(__name__)

# Type alias for state change callback
StateChangeCallback = Callable[[str, str, str], None]
UnitAction = Literal["start", "stop", "restart"]


class ServiceActionError(Exception):
    """systemd or polkit refused an action. The message is shown to the user."""


class SystemdMonitor:
    def __init__(self):
        self._bus = None
        self._manager = None
        self._unit_proxies: dict[str, ProxyObject] = {}
        self._callbacks: list[StateChangeCallback] = []
        self._available = False

    @property
    def available(self) -> bool:
        return self._available

    async def connect(self) -> None:
        try:
            self._bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
            introspection = await self._bus.introspect(
                "org.freedesktop.systemd1", "/org/freedesktop/systemd1"
            )
            proxy = self._bus.get_proxy_object(
                "org.freedesktop.systemd1",
                "/org/freedesktop/systemd1",
                introspection,
            )
            self._manager = proxy.get_interface("org.freedesktop.systemd1.Manager")
            self._available = True
            logger.info("Connected to systemd D-Bus")
        except Exception as e:
            logger.warning("Could not connect to systemd D-Bus: %s", e)
            self._available = False

    async def disconnect(self) -> None:
        if self._bus:
            self._bus.disconnect()
            self._bus = None
            self._manager = None
            self._available = False

    def on_state_change(self, callback: StateChangeCallback) -> None:
        self._callbacks.append(callback)

    async def _get_unit_proxy(self, unit_name: str) -> ProxyObject | None:
        if not self._available or not self._manager:
            return None
        if unit_name in self._unit_proxies:
            return self._unit_proxies[unit_name]
        try:
            path = await self._manager.call_load_unit(unit_name)
            introspection = await self._bus.introspect("org.freedesktop.systemd1", path)
        except Exception as e:
            logger.warning("Could not load unit %s: %s", unit_name, e)
            return None
        proxy = self._bus.get_proxy_object("org.freedesktop.systemd1", path, introspection)
        self._unit_proxies[unit_name] = proxy
        return proxy

    async def get_unit_status(self, unit_name: str) -> SystemdUnitStatus:
        if not self._available or not self._bus:
            return SystemdUnitStatus(
                unit=unit_name,
                active_state="unknown",
                sub_state="unknown",
                load_state="unknown",
            )

        try:
            proxy = await self._get_unit_proxy(unit_name)
            if not proxy:
                return SystemdUnitStatus(
                    unit=unit_name,
                    active_state="unknown",
                    sub_state="unknown",
                    load_state="not-found",
                )

            unit_iface = proxy.get_interface("org.freedesktop.systemd1.Unit")
            service_iface = proxy.get_interface("org.freedesktop.systemd1.Service")

            active_state = await unit_iface.get_active_state()
            sub_state = await unit_iface.get_sub_state()
            load_state = await unit_iface.get_load_state()
            active_enter_ts = await unit_iface.get_active_enter_timestamp()

            memory_bytes = None
            cpu_usage_ns = None
            try:
                memory_bytes = await service_iface.get_memory_current()
                if memory_bytes == 2**64 - 1:  # systemd returns max uint64 when N/A
                    memory_bytes = None
            except Exception:
                pass
            try:
                cpu_usage_ns = await service_iface.get_cpu_usage_n_sec()
                if cpu_usage_ns == 2**64 - 1:
                    cpu_usage_ns = None
            except Exception:
                pass

            return SystemdUnitStatus(
                unit=unit_name,
                active_state=active_state,
                sub_state=sub_state,
                load_state=load_state,
                memory_bytes=memory_bytes,
                cpu_usage_ns=cpu_usage_ns,
                active_enter_timestamp=active_enter_ts,
            )
        except Exception as e:
            logger.warning("Error getting status for %s: %s", unit_name, e)
            return SystemdUnitStatus(
                unit=unit_name,
                active_state="unknown",
                sub_state="unknown",
                load_state="error",
            )

    async def control_unit(self, unit_name: str, action: UnitAction) -> None:
        """Queue a start, stop or restart job. Raises ServiceActionError when refused."""
        if not self._available or not self._manager:
            raise ServiceActionError("Not connected to systemd")
        call = {
            "start": self._manager.call_start_unit,
            "stop": self._manager.call_stop_unit,
            "restart": self._manager.call_restart_unit,
        }[action]
        try:
            # Lets polkit ask for a password on the desktop instead of refusing outright.
            await call(unit_name, "replace", flags=MessageFlag.ALLOW_INTERACTIVE_AUTHORIZATION)
        except Exception as e:
            logger.error("Failed to %s %s: %s", action, unit_name, e)
            raise ServiceActionError(str(e) or f"Could not {action} {unit_name}") from e

    async def subscribe_unit_changes(self, unit_names: list[str]) -> None:
        """Subscribe to PropertiesChanged signals for the given units."""
        if not self._available or not self._bus:
            return
        try:
            await self._manager.call_subscribe()
        except Exception as e:
            logger.warning("Could not subscribe to systemd signals: %s", e)
            return

        for unit_name in unit_names:
            try:
                proxy = await self._get_unit_proxy(unit_name)
                if not proxy:
                    continue
                props_iface = proxy.get_interface("org.freedesktop.DBus.Properties")
                status = await self.get_unit_status(unit_name)
                props_iface.on_properties_changed(
                    self._make_change_handler(unit_name, status.active_state, status.sub_state)
                )
                logger.info("Subscribed to changes for %s", unit_name)
            except Exception as e:
                logger.warning("Could not subscribe to %s: %s", unit_name, e)

    def _make_change_handler(self, unit_name: str, active: str, sub: str):
        """Report state changes, filling in whichever half a signal leaves out."""
        state = {"ActiveState": active, "SubState": sub}

        def handler(_interface: str, changed: dict[str, Variant], _invalidated: list[str]) -> None:
            new = {key: changed[key].value for key in state if key in changed}
            if not new or new.items() <= state.items():
                return
            state.update(new)
            for callback in self._callbacks:
                callback(unit_name, state["ActiveState"], state["SubState"])

        return handler

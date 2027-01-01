from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException

from backend.config import GruvBoardConfig
from backend.models.schemas import ServiceActionResponse
from backend.services.systemd_monitor import ServiceActionError, SystemdMonitor


def create_services_router(config: GruvBoardConfig, systemd: SystemdMonitor) -> APIRouter:
    router = APIRouter(prefix="/api/services", tags=["services"])
    allowed = {app.systemd_unit for app in config.apps if app.systemd_unit}

    @router.post("/{unit}/{action}", response_model=ServiceActionResponse)
    async def control_service(unit: str, action: Literal["start", "stop", "restart"]):
        # Only units in our config can be controlled.
        if unit not in allowed:
            raise HTTPException(
                status_code=403,
                detail=f"Unit '{unit}' is not managed by GruvBoard",
            )
        try:
            await systemd.control_unit(unit, action)
        except ServiceActionError as exc:
            return ServiceActionResponse(
                unit=unit, action=action, success=False, message=str(exc)
            )
        return ServiceActionResponse(
            unit=unit, action=action, success=True, message=f"{action.capitalize()} requested"
        )

    return router

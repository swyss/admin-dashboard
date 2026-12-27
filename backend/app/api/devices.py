"""Device manager: viewers read, controllers operate, administrators configure and pair."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path, Query, Response
from starlette.concurrency import run_in_threadpool

from app.context import Ctx
from app.core.errors import not_found
from app.core.security import AdminUser, ControllerUser, CurrentUser
from app.models.devices import (
    AutomationDevice,
    ConfigField,
    DeviceActionRequest,
    DeviceControl,
    DeviceCreate,
    DeviceEvent,
    DeviceSummary,
    DeviceUpdate,
    PairingAccept,
    PairingSession,
    PairingStart,
)
from app.services.devices import CONFIG_SCHEMAS

router = APIRouter(prefix="/automation", tags=["automation"])
DeviceId = Annotated[int, Path(ge=1, le=2**31)]


@router.get("/devices", response_model=list[AutomationDevice])
async def list_devices(_user: CurrentUser, ctx: Ctx) -> list[AutomationDevice]:
    return await run_in_threadpool(ctx.devices.all)


@router.get("/summary", response_model=DeviceSummary)
async def summary(_user: CurrentUser, ctx: Ctx) -> DeviceSummary:
    return await run_in_threadpool(ctx.devices.summary)


@router.get("/schema", response_model=dict[str, list[ConfigField]])
async def schema(_user: CurrentUser) -> dict[str, list[ConfigField]]:
    """Configuration fields per device kind (drives the configuration form)."""
    return CONFIG_SCHEMAS


@router.get("/devices/{device_id}", response_model=AutomationDevice)
async def get_device(device_id: DeviceId, _user: CurrentUser, ctx: Ctx) -> AutomationDevice:
    return await run_in_threadpool(ctx.devices.get, device_id)


@router.post("/devices", response_model=AutomationDevice, status_code=201)
async def create_device(body: DeviceCreate, admin: AdminUser, ctx: Ctx) -> AutomationDevice:
    return await run_in_threadpool(ctx.devices.create, body, admin.username)


@router.patch("/devices/{device_id}", response_model=AutomationDevice)
async def update_device(device_id: DeviceId, body: DeviceUpdate, admin: AdminUser, ctx: Ctx) -> AutomationDevice:
    return await run_in_threadpool(ctx.devices.update, device_id, body, admin.username)


@router.delete("/devices/{device_id}", status_code=204)
async def delete_device(device_id: DeviceId, admin: AdminUser, ctx: Ctx) -> Response:
    await run_in_threadpool(ctx.devices.delete, device_id, admin.username)
    return Response(status_code=204)


@router.post("/devices/{device_id}/control", response_model=AutomationDevice)
async def control(device_id: DeviceId, body: DeviceControl, user: ControllerUser, ctx: Ctx) -> AutomationDevice:
    return await run_in_threadpool(ctx.devices.control, device_id, body, user.username)


@router.post("/devices/{device_id}/actions", response_model=AutomationDevice)
async def action(device_id: DeviceId, body: DeviceActionRequest, user: ControllerUser, ctx: Ctx) -> AutomationDevice:
    return await run_in_threadpool(ctx.devices.action, device_id, body.action, user.username)


@router.get("/events", response_model=list[DeviceEvent])
async def events(
    _user: CurrentUser,
    ctx: Ctx,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    device_id: Annotated[int | None, Query(alias="deviceId", ge=1)] = None,
) -> list[DeviceEvent]:
    return await run_in_threadpool(ctx.devices.events, limit, device_id)


# -----------------------------------------------------------------------------
# Pairing
# -----------------------------------------------------------------------------
@router.post("/pairing", response_model=PairingSession)
async def start_pairing(body: PairingStart, admin: AdminUser, ctx: Ctx) -> PairingSession:
    return await run_in_threadpool(ctx.devices.start_pairing, body.gateway_id, body.duration_seconds, admin.username)


@router.get("/pairing/{device_id}", response_model=PairingSession)
async def get_pairing(device_id: DeviceId, _admin: AdminUser, ctx: Ctx) -> PairingSession:
    session = ctx.devices.pairing(device_id)
    if session is None:
        raise not_found("Pairing session")
    return session


@router.delete("/pairing/{device_id}", status_code=204)
async def stop_pairing(device_id: DeviceId, admin: AdminUser, ctx: Ctx) -> Response:
    await run_in_threadpool(ctx.devices.stop_pairing, device_id, admin.username)
    return Response(status_code=204)


@router.post("/pairing/{device_id}/accept", response_model=AutomationDevice, status_code=201)
async def accept(device_id: DeviceId, body: PairingAccept, admin: AdminUser, ctx: Ctx) -> AutomationDevice:
    return await run_in_threadpool(
        ctx.devices.accept, device_id, body.candidate_id, body.name, body.room, admin.username
    )

"""Smart home: everyone signed in sees, controllers operate, administrators connect vendors and unlock."""

from __future__ import annotations

import asyncio
from typing import Annotated, Literal
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Path, Query, Request, Response
from fastapi.responses import RedirectResponse

from app.context import Ctx
from app.core.errors import AppError, forbidden
from app.core.security import AdminUser, ControllerUser, CurrentUser
from app.models.auth import Role
from app.models.smarthome import (
    BridgeCandidate,
    Command,
    OAuthCode,
    OAuthStart,
    OAuthStartResult,
    PairRequest,
    PairResult,
    RoomCommand,
    SmartDevice,
    SmartHomeState,
)
from app.services.smarthome import hue, setup

router = APIRouter(prefix="/smarthome", tags=["smarthome"])
ItemPath = Annotated[str, Path(pattern=r"^(hue|smartthings|google|demo):[A-Za-z0-9_.\-]{1,200}$")]
OAuthVendor = Literal["smartthings", "google"]
ConnectionVendor = Literal["hue", "smartthings", "google"]
FRONTEND_PATH = "/smarthome"


@router.get("", response_model=SmartHomeState)
async def state(_user: CurrentUser, ctx: Ctx) -> SmartHomeState:
    return ctx.smarthome.snapshot()


@router.post("/refresh", response_model=SmartHomeState)
async def refresh(_user: ControllerUser, ctx: Ctx) -> SmartHomeState:
    await ctx.smarthome.refresh_all()
    return ctx.smarthome.snapshot()


@router.post("/devices/{device_id}/command", response_model=SmartDevice)
async def command(device_id: ItemPath, body: Command, user: ControllerUser, ctx: Ctx) -> SmartDevice:
    # Opening a lock is a security decision: administrators only
    if body.type == "unlock" and user.role != Role.ADMIN:
        raise forbidden()
    return await ctx.smarthome.command(device_id, body, user.username)


@router.post("/rooms/{room_id}/command", status_code=204)
async def room_command(room_id: ItemPath, body: RoomCommand, user: ControllerUser, ctx: Ctx) -> Response:
    await ctx.smarthome.room_command(room_id, body, user.username)
    return Response(status_code=204)


@router.post("/scenes/{scene_id}/activate", status_code=204)
async def activate_scene(scene_id: ItemPath, user: ControllerUser, ctx: Ctx) -> Response:
    await ctx.smarthome.activate_scene(scene_id, user.username)
    return Response(status_code=204)


# -----------------------------------------------------------------------------
# Connections (administrators)
# -----------------------------------------------------------------------------
def _require_store(ctx: Ctx) -> None:
    if not ctx.smarthome_credentials.writable:
        raise AppError(409, "SECRETS_DISABLED", "SETTINGS_SECRET_KEY is not configured: credentials cannot be stored")


@router.get("/hue/discover", response_model=list[BridgeCandidate])
async def discover_bridges(_user: AdminUser) -> list[BridgeCandidate]:
    async with httpx.AsyncClient() as http:
        try:
            return await hue.discover(http)
        except httpx.HTTPError as exc:
            raise AppError(502, "DISCOVERY_FAILED", f"Hue discovery not reachable: {exc}") from exc


@router.post("/hue/pair", response_model=PairResult)
async def pair_bridge(body: PairRequest, user: AdminUser, ctx: Ctx) -> PairResult:
    _require_store(ctx)
    data = await hue.pair_bridge(body.host)
    await asyncio.to_thread(ctx.smarthome_credentials.put, "hue", data, user.username)
    await ctx.smarthome.rebuild()
    ctx.smarthome.log(user.username, "Hue Bridge", f"paired {data.get('bridge_id') or body.host}", True)
    return PairResult(paired=True, message="paired", bridge_id=data.get("bridge_id"))


@router.post("/oauth/{vendor}/start", response_model=OAuthStartResult)
async def oauth_start(
    vendor: OAuthVendor,
    body: OAuthStart,
    request: Request,
    user: AdminUser,
    ctx: Ctx,
    manual: Annotated[bool, Query()] = False,
) -> OAuthStartResult:
    _require_store(ctx)
    redirect_uri = setup.check_redirect_uri(body.redirect_uri, request.headers.get("origin"), manual)
    state_token = ctx.smarthome.create_state(vendor, user.username, redirect_uri)
    url = setup.authorize_url(ctx.settings, vendor, redirect_uri, state_token)
    return OAuthStartResult(authorize_url=url, state=state_token)


async def _finish(ctx: Ctx, state_token: str, code: str, username: str) -> str:
    entry = ctx.smarthome.consume_state(state_token, username)
    tokens = await setup.exchange_code(ctx.settings, entry.vendor, code, entry.redirect_uri)
    await asyncio.to_thread(ctx.smarthome_credentials.put, entry.vendor, tokens.to_dict(), username)
    await ctx.smarthome.rebuild()
    ctx.smarthome.log(username, entry.vendor, "connected", True)
    return entry.vendor


@router.get("/oauth/callback", include_in_schema=False)
async def oauth_callback(
    user: AdminUser,
    ctx: Ctx,
    state: Annotated[str, Query(pattern=r"^[A-Za-z0-9_\-]{20,100}$")],
    code: Annotated[str | None, Query(max_length=2048)] = None,
    error: Annotated[str | None, Query(max_length=100)] = None,
) -> RedirectResponse:
    """Redirect target of the vendor; returns to the connection page with the result."""
    params = {"tab": "connections"}
    try:
        if error or not code:
            ctx.smarthome.consume_state(state, user.username)
            raise AppError(400, "OAUTH_DENIED", "Authorization was denied or cancelled")
        params["connected"] = await _finish(ctx, state, code, user.username)
    except AppError as exc:
        params["error"] = exc.code
    # Relative redirect: stays on the origin the user came from
    return RedirectResponse(f"{FRONTEND_PATH}?{urlencode(params)}", status_code=303)


@router.post("/oauth/code", response_model=SmartHomeState)
async def oauth_code(body: OAuthCode, user: AdminUser, ctx: Ctx) -> SmartHomeState:
    """Manual flow: the user pastes the `code` from the redirect address."""
    _require_store(ctx)
    await _finish(ctx, body.state, body.code, user.username)
    return ctx.smarthome.snapshot()


@router.delete("/connections/{vendor}", response_model=SmartHomeState)
async def disconnect(vendor: ConnectionVendor, user: AdminUser, ctx: Ctx) -> SmartHomeState:
    """Removes stored keys / tokens (a personal token in the settings stays until removed there)."""
    await asyncio.to_thread(ctx.smarthome_credentials.delete, vendor)
    await ctx.smarthome.rebuild()
    ctx.smarthome.log(user.username, vendor, "disconnected", True)
    return ctx.smarthome.snapshot()

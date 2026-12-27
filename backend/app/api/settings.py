"""Settings page (administrators) and component defaults (read by every signed-in user)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path, Query, Response
from starlette.concurrency import run_in_threadpool

from app import runtime
from app.context import Ctx
from app.core.security import AdminUser, CurrentUser
from app.models.settings import ComponentDefaults, ComponentDefaultsUpdate, SettingsEvent, SettingsState, SettingsUpdate

router = APIRouter(prefix="/settings", tags=["settings"])
Component = Annotated[str, Path(pattern=r"^[A-Z][A-Za-z0-9]{1,63}$")]


@router.get("", response_model=SettingsState)
async def get_settings(_user: AdminUser, ctx: Ctx) -> SettingsState:
    return await runtime.state(ctx)


@router.put("", response_model=SettingsState)
async def update_settings(body: SettingsUpdate, user: AdminUser, ctx: Ctx) -> SettingsState:
    await runtime.update(ctx, body, user.username)
    return await runtime.state(ctx)


@router.get("/events", response_model=list[SettingsEvent])
async def events(_user: AdminUser, ctx: Ctx, limit: Annotated[int, Query(ge=1, le=200)] = 50) -> list[SettingsEvent]:
    return await run_in_threadpool(ctx.config.events, limit)


@router.get("/components", response_model=ComponentDefaults)
async def component_defaults(_user: CurrentUser, ctx: Ctx) -> ComponentDefaults:
    return await run_in_threadpool(ctx.config.component_defaults)


@router.put("/components/{component}", response_model=ComponentDefaults)
async def save_component(
    component: Component, body: ComponentDefaultsUpdate, user: AdminUser, ctx: Ctx
) -> ComponentDefaults:
    await run_in_threadpool(ctx.config.save_component, component, body.values, user.username)
    return await run_in_threadpool(ctx.config.component_defaults)


@router.delete("/components", status_code=204)
async def reset_components(user: AdminUser, ctx: Ctx) -> Response:
    await run_in_threadpool(ctx.config.reset_components, user.username)
    return Response(status_code=204)

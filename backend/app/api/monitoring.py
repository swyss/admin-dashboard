"""Network and system dashboards (host running the backend)."""

from __future__ import annotations

from fastapi import APIRouter
from starlette.concurrency import run_in_threadpool

from app.context import Ctx
from app.core.security import AdminUser, CurrentUser
from app.models.auth import Role
from app.models.monitoring import DatastoreStat, NetworkOverview, SystemOverview
from app.services.system import gather_datastores

router = APIRouter(tags=["monitoring"])


@router.get("/network", response_model=NetworkOverview)
async def network(_user: CurrentUser, ctx: Ctx) -> NetworkOverview:
    return await run_in_threadpool(ctx.network.overview)


@router.post("/network/probes/run", response_model=NetworkOverview)
async def run_probes(_admin: AdminUser, ctx: Ctx) -> NetworkOverview:
    """Probes the configured targets immediately (targets cannot be passed in)."""
    await ctx.network.run_probes(force=True)
    return await run_in_threadpool(ctx.network.overview)


@router.get("/system", response_model=SystemOverview)
async def system(user: CurrentUser, ctx: Ctx) -> SystemOverview:
    # Process names can reveal internals: administrators only
    return await run_in_threadpool(ctx.system.overview, user.role is Role.ADMIN)


@router.get("/system/datastores", response_model=list[DatastoreStat])
async def datastores(_user: CurrentUser, ctx: Ctx) -> list[DatastoreStat]:
    return await gather_datastores(ctx.database, ctx.redis, ctx.history.ping)

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Path

from app.context import Ctx
from app.core.errors import not_found
from app.core.security import AdminUser, CurrentUser
from app.models.dashboard import ActivityDay, Alarm, Device, Kpi

logger = logging.getLogger(__name__)
router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/kpis", response_model=Kpi)
async def kpis(_user: CurrentUser, ctx: Ctx) -> Kpi:
    return ctx.simulator.kpis()


@router.get("/devices", response_model=list[Device])
async def devices(_user: CurrentUser, ctx: Ctx) -> list[Device]:
    return ctx.simulator.devices()


@router.get("/activity", response_model=list[ActivityDay])
async def activity(_user: CurrentUser, ctx: Ctx) -> list[ActivityDay]:
    return ctx.simulator.activity()


@router.get("/alarms", response_model=list[Alarm])
async def alarms(_user: CurrentUser, ctx: Ctx) -> list[Alarm]:
    return ctx.simulator.alarms()


@router.post("/alarms/{alarm_id}/ack", response_model=Alarm)
async def acknowledge(
    alarm_id: Annotated[str, Path(pattern=r"^alm-\d{1,6}$")],
    user: AdminUser,
    ctx: Ctx,
) -> Alarm:
    alarm = ctx.simulator.acknowledge(alarm_id, user.username)
    if alarm is None:
        raise not_found("Alarm")
    logger.info("Alarm %s acknowledged by %s", alarm_id, user.username)
    return alarm

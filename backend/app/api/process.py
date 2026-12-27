"""Process dashboard: everyone signed in watches, controllers operate, administrators bypass interlocks."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path

from app.context import Ctx
from app.core.security import AdminUser, ControllerUser, CurrentUser
from app.models.process import BypassUpdate, CommandRequest, Loop, LoopUpdate, ProcessState

router = APIRouter(prefix="/process", tags=["process"])
LoopTag = Annotated[str, Path(pattern=r"^[A-Z]{2,4}-\d{3}$")]
InterlockId = Annotated[str, Path(pattern=r"^[a-z]{1,20}$")]


@router.get("", response_model=ProcessState)
async def state(_user: CurrentUser, ctx: Ctx) -> ProcessState:
    return ctx.process.snapshot()


@router.post("/command", response_model=ProcessState)
async def command(body: CommandRequest, user: ControllerUser, ctx: Ctx) -> ProcessState:
    ctx.process.command(body.command, user.username)
    return ctx.process.snapshot()


@router.put("/loops/{tag}", response_model=Loop)
async def update_loop(tag: LoopTag, body: LoopUpdate, user: ControllerUser, ctx: Ctx) -> Loop:
    return ctx.process.update_loop(tag, body, user.username)


@router.put("/interlocks/{key}", response_model=ProcessState)
async def bypass(key: InterlockId, body: BypassUpdate, user: AdminUser, ctx: Ctx) -> ProcessState:
    ctx.process.set_bypass(key, body.bypassed, user.username)
    return ctx.process.snapshot()

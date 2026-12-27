from __future__ import annotations

import asyncio
from collections import Counter
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Query, Request
from fastapi.responses import StreamingResponse

from app.context import Ctx
from app.core.errors import AppError
from app.core.security import CurrentUser
from app.models.base import ApiErrorResponse
from app.models.dashboard import Telemetry, TelemetryPoint

router = APIRouter(prefix="/telemetry", tags=["telemetry"])

TELEMETRY_EVENT = "telemetry"
MAX_STREAMS_PER_SESSION = 5
HEARTBEAT_SECONDS = 15.0
_open_streams: Counter[str] = Counter()


def _event(sample: Telemetry) -> str:
    return f"event: {TELEMETRY_EVENT}\ndata: {sample.model_dump_json(by_alias=True)}\n\n"


@router.get("/latest", response_model=Telemetry)
async def latest(_user: CurrentUser, ctx: Ctx) -> Telemetry:
    return ctx.simulator.latest()


@router.get("/history", response_model=list[TelemetryPoint], responses={503: {"model": ApiErrorResponse}})
async def history(
    _user: CurrentUser,
    ctx: Ctx,
    minutes: Annotated[int, Query(ge=1, le=24 * 60)] = 60,
    points: Annotated[int, Query(ge=10, le=1000)] = 120,
) -> list[TelemetryPoint]:
    """Downsampled history from InfluxDB (503 while InfluxDB is unavailable)."""
    return await ctx.history.query(minutes, points)


@router.get(
    "/stream",
    response_class=StreamingResponse,
    responses={200: {"content": {"text/event-stream": {}}, "description": "Server-Sent Events of Telemetry"}},
)
async def stream(_user: CurrentUser, request: Request, ctx: Ctx) -> StreamingResponse:
    session_id: str = request.state.session_id
    if _open_streams[session_id] >= MAX_STREAMS_PER_SESSION:
        raise AppError(429, "TOO_MANY_STREAMS", "Too many concurrent streams")
    _open_streams[session_id] += 1
    queue = ctx.simulator.subscribe()

    async def events() -> AsyncIterator[str]:
        try:
            yield "retry: 3000\n\n"
            yield _event(ctx.simulator.latest())
            while not await request.is_disconnected():
                try:
                    sample = await asyncio.wait_for(queue.get(), timeout=HEARTBEAT_SECONDS)
                    yield _event(sample)
                except TimeoutError:
                    yield ": ping\n\n"
        finally:
            ctx.simulator.unsubscribe(queue)
            _open_streams[session_id] -= 1
            if _open_streams[session_id] <= 0:
                del _open_streams[session_id]

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
    )

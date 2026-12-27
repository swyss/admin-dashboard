from __future__ import annotations

import asyncio
import contextlib
import json
import socket

import httpx
import uvicorn
from app.main import create_app
from app.services.simulator import Simulator

from tests.conftest import VIEWER, XHR, make_context, make_settings


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


async def test_sse_stream_delivers_telemetry() -> None:
    # ASGITransport buffers streaming bodies, so run a real server.
    settings = make_settings(telemetry_interval_ms=100)
    ctx = make_context(settings, simulator=Simulator())
    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(settings, ctx), host="127.0.0.1", port=port, log_level="warning"))
    task = asyncio.create_task(server.serve())
    try:
        while not server.started:  # noqa: ASYNC110 - uvicorn exposes no startup event
            await asyncio.sleep(0.05)
        events: list[dict[str, object]] = []
        async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{port}") as client:
            assert (await client.post("/api/v1/auth/login", json=VIEWER, headers=XHR)).status_code == 200

            async def read() -> None:
                async with client.stream("GET", "/api/v1/telemetry/stream") as stream:
                    assert stream.headers["content-type"].startswith("text/event-stream")
                    async for line in stream.aiter_lines():
                        if line.startswith("data: "):
                            events.append(json.loads(line[6:]))
                            if len(events) >= 3:
                                return

            await asyncio.wait_for(read(), timeout=5)
        assert {"pvPowerKw", "socPct", "cellVoltages"} <= events[-1].keys()
        assert events[-1]["ts"] != events[0]["ts"]
    finally:
        server.should_exit = True
        with contextlib.suppress(asyncio.CancelledError):
            await asyncio.wait_for(task, timeout=5)

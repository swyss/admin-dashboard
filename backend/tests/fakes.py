"""HTTP fake of the InfluxDB 2 API (no database engine; only request/response checks)."""

from __future__ import annotations

import json
from typing import Any

import httpx
from app.services.history import InfluxHistory

TOKEN = "influx-test-token"
ORG = "test-org"
BUCKET = "telemetry"

QUERY_CSV = (
    ",result,table,_time,battery_power_kw,grid_power_kw,load_power_kw,pv_power_kw,soc_pct\r\n"
    ",_result,0,2026-12-19T08:00:00Z,1,2,3,4.5,55\r\n"
    ",_result,0,2026-12-19T08:00:30Z,1,2,3,5.5,56\r\n"
)


class FakeInflux:
    """Callable for httpx.MockTransport. `fail=True` simulates an outage (503)."""

    def __init__(self) -> None:
        self.writes: list[str] = []
        self.queries: list[str] = []
        self.fail = False

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.headers.get("authorization") != f"Token {TOKEN}":
            return httpx.Response(401, json={"code": "unauthorized"})
        if self.fail:
            return httpx.Response(503)
        path = request.url.path
        if path == "/api/v2/buckets":
            found = request.url.params.get("name") == BUCKET and request.url.params.get("org") == ORG
            return httpx.Response(200, json={"buckets": [{"name": BUCKET}] if found else []})
        if path == "/api/v2/write":
            assert request.url.params["bucket"] == BUCKET and request.url.params["precision"] == "ms"
            self.writes.append(request.content.decode())
            return httpx.Response(204)
        if path == "/api/v2/query":
            body: dict[str, Any] = json.loads(request.content)
            self.queries.append(body["query"])
            return httpx.Response(200, text=QUERY_CSV)
        if path == "/health":
            return httpx.Response(200, json={"status": "pass"})
        return httpx.Response(404)


def fake_history(fake: FakeInflux | None = None, *, token: str = TOKEN, bucket: str = BUCKET) -> InfluxHistory:
    handler = fake if fake is not None else FakeInflux()
    return InfluxHistory(
        "http://influx.test:8086",
        token,
        ORG,
        bucket,
        transport=httpx.MockTransport(handler),
        sync_transport=httpx.MockTransport(handler),
    )

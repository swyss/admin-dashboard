"""Telemetry history in InfluxDB 2 (Docker container).

The simulator publishes samples; a recorder task writes them in batches as line
protocol. Queries return downsampled points (Flux aggregateWindow) for the
dashboard trend. While InfluxDB is unreachable, unsent lines are kept in a
bounded retry buffer and history queries answer 503.
"""

from __future__ import annotations

import asyncio
import contextlib
import csv
import io
import logging
import time
from datetime import datetime
from typing import Protocol

import httpx

from app.core.errors import DatastoreUnavailableError
from app.models.dashboard import Telemetry, TelemetryPoint

logger = logging.getLogger(__name__)

FIELDS = ("pv_power_kw", "load_power_kw", "grid_power_kw", "battery_power_kw", "soc_pct")
EXTRA_FIELDS = ("battery_temp_c", "frequency_hz", "tank_level_pct", "pressure_bar")
MEASUREMENT = "telemetry"


class HistoryUnavailableError(DatastoreUnavailableError):
    pass


class TelemetryHistory(Protocol):
    backend: str

    def check(self) -> None: ...
    async def record(self, sample: Telemetry) -> None: ...
    async def query(self, minutes: int, points: int) -> list[TelemetryPoint]: ...
    async def ping(self) -> bool: ...
    async def close(self) -> None: ...


class InfluxHistory:
    """InfluxDB 2.x HTTP API client (write: line protocol, query: Flux with CSV result)."""

    backend = "influxdb"
    BATCH_SIZE = 10
    FLUSH_SECONDS = 5.0
    MAX_PENDING_LINES = 10_000  # ~2.8 h at 1 Hz; oldest lines are dropped beyond that

    def __init__(
        self,
        url: str,
        token: str,
        org: str,
        bucket: str,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        sync_transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._url = url.rstrip("/")
        self._headers = {"Authorization": f"Token {token}"}
        self._client = httpx.AsyncClient(base_url=self._url, headers=self._headers, timeout=10.0, transport=transport)
        self._sync_transport = sync_transport
        self._org = org
        self._bucket = bucket
        self._pending: list[str] = []
        self._last_flush = time.monotonic()
        self._last_error_log = 0.0

    # -------------------------------------------------------------------------
    # Startup check (synchronous, fail fast)
    # -------------------------------------------------------------------------
    def check(self) -> None:
        """Verifies reachability and that token, org and bucket are valid."""
        try:
            with httpx.Client(
                base_url=self._url, headers=self._headers, timeout=5.0, transport=self._sync_transport
            ) as client:
                response = client.get("/api/v2/buckets", params={"org": self._org, "name": self._bucket})
        except httpx.HTTPError as exc:
            raise HistoryUnavailableError(f"InfluxDB not reachable at {self._url}: {exc}") from exc
        if response.status_code == 401:
            raise HistoryUnavailableError("InfluxDB rejected the token (INFLUX_TOKEN)")
        if response.status_code != 200:
            raise HistoryUnavailableError(f"InfluxDB check failed: HTTP {response.status_code}")
        if not response.json().get("buckets"):
            raise HistoryUnavailableError(f"InfluxDB bucket {self._bucket!r} not found in org {self._org!r}")

    # -------------------------------------------------------------------------
    # Write
    # -------------------------------------------------------------------------
    @staticmethod
    def to_line(sample: Telemetry) -> str:
        fields = ",".join(f"{f}={float(getattr(sample, f))}" for f in (*FIELDS, *EXTRA_FIELDS))
        flags = f"pump_running={str(sample.pump_running).lower()},valve_open={str(sample.valve_open).lower()}"
        return f"{MEASUREMENT} {fields},{flags} {sample.ts}"

    @property
    def pending(self) -> int:
        return len(self._pending)

    async def record(self, sample: Telemetry) -> None:
        self._pending.append(self.to_line(sample))
        if len(self._pending) > self.MAX_PENDING_LINES:
            del self._pending[: len(self._pending) - self.MAX_PENDING_LINES]
        due = time.monotonic() - self._last_flush > self.FLUSH_SECONDS
        if len(self._pending) >= self.BATCH_SIZE or due:
            await self.flush()

    async def flush(self) -> None:
        if not self._pending:
            return
        self._last_flush = time.monotonic()
        lines = self._pending[:]
        try:
            response = await self._client.post(
                "/api/v2/write",
                params={"org": self._org, "bucket": self._bucket, "precision": "ms"},
                content="\n".join(lines).encode(),
                headers={"Content-Type": "text/plain; charset=utf-8"},
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            self._log_error("InfluxDB write failed, %s lines kept for retry: %s", len(self._pending), exc)
            return
        del self._pending[: len(lines)]

    # -------------------------------------------------------------------------
    # Query
    # -------------------------------------------------------------------------
    async def query(self, minutes: int, points: int) -> list[TelemetryPoint]:
        window = max(1, (minutes * 60) // max(1, points))
        field_filter = " or ".join(f'r._field == "{f}"' for f in FIELDS)
        flux = f"""
from(bucket: "{self._bucket}")
  |> range(start: -{int(minutes)}m)
  |> filter(fn: (r) => r._measurement == "{MEASUREMENT}")
  |> filter(fn: (r) => {field_filter})
  |> aggregateWindow(every: {int(window)}s, fn: mean, createEmpty: false)
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
  |> keep(columns: ["_time", {", ".join(f'"{f}"' for f in FIELDS)}])
  |> sort(columns: ["_time"])
"""
        try:
            response = await self._client.post(
                "/api/v2/query",
                params={"org": self._org},
                json={"query": flux, "type": "flux", "dialect": {"annotations": [], "header": True}},
                headers={"Accept": "application/csv"},
            )
            response.raise_for_status()
            return self.parse_csv(response.text)
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            self._log_error("InfluxDB query failed: %s", exc)
            raise HistoryUnavailableError("InfluxDB query failed") from exc

    @staticmethod
    def parse_csv(text: str) -> list[TelemetryPoint]:
        points = []
        for row in csv.DictReader(io.StringIO(text)):
            if not row.get("_time") or row.get("_time") == "_time":
                continue
            ts = int(datetime.fromisoformat(row["_time"].replace("Z", "+00:00")).timestamp() * 1000)
            values = {f: round(float(row[f]), 3) if row.get(f) not in (None, "") else 0.0 for f in FIELDS}
            points.append(TelemetryPoint(ts=ts, **values))
        return points

    # -------------------------------------------------------------------------
    # Lifecycle
    # -------------------------------------------------------------------------
    async def ping(self) -> bool:
        try:
            response = await self._client.get("/health")
            return response.status_code == 200
        except httpx.HTTPError:
            return False

    async def close(self) -> None:
        with contextlib.suppress(Exception):
            await self.flush()
        await self._client.aclose()

    def _log_error(self, message: str, *args: object) -> None:
        # Avoid log flooding while InfluxDB is down
        if time.monotonic() - self._last_error_log > 60:
            self._last_error_log = time.monotonic()
            logger.warning(message, *args)


async def run_recorder(queue: asyncio.Queue[Telemetry], history: TelemetryHistory) -> None:
    while True:
        sample = await queue.get()
        try:
            await history.record(sample)
        except Exception:  # never let the recorder die
            logger.exception("Recording telemetry failed")

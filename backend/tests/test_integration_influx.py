"""Integration test against the real InfluxDB container.

`python admin.py test` recreates the bucket `telemetry_test` (1 h retention) and sets
TEST_INFLUX_URL, TEST_INFLUX_TOKEN, TEST_INFLUX_ORG and TEST_INFLUX_BUCKET.
The application bucket is never touched.
"""

from __future__ import annotations

import asyncio
import os
import time

import pytest
from app.models.dashboard import Telemetry
from app.services.history import InfluxHistory
from app.services.simulator import Simulator

ENV = {name: os.environ.get(f"TEST_INFLUX_{name}", "") for name in ("URL", "TOKEN", "ORG", "BUCKET")}

pytestmark = pytest.mark.skipif(not all(ENV.values()), reason="TEST_INFLUX_* not set (run via python admin.py test)")


def _sample(ts: int, pv: float) -> Telemetry:
    return Simulator(seed=2, clock=lambda: ts / 1000).latest().model_copy(update={"ts": ts, "pv_power_kw": pv})


async def test_write_and_query_roundtrip() -> None:
    history = InfluxHistory(ENV["URL"], ENV["TOKEN"], ENV["ORG"], ENV["BUCKET"])
    history.check()
    assert await history.ping()
    now = int(time.time() * 1000)
    for i in range(InfluxHistory.BATCH_SIZE * 2):
        await history.record(_sample(now - (20 - i) * 1000, pv=float(i)))
    await history.flush()
    assert history.pending == 0

    points = []
    for _ in range(20):  # writes become visible asynchronously
        points = await history.query(minutes=5, points=10)
        if points:
            break
        await asyncio.sleep(0.25)
    assert points and all(0 <= p.pv_power_kw < 20 for p in points)
    await history.close()

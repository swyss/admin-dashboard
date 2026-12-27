"""Network and system monitoring (real psutil data, probes against a local TCP server)."""

from __future__ import annotations

import asyncio
import socket

import pytest
from app.core.validators import ProbeTarget, parse_target
from app.services.network import NetworkMonitor, probe
from app.services.system import SystemMonitor
from fastapi.testclient import TestClient

from tests.conftest import ADMIN, VIEWER, XHR, login, make_settings


def test_parse_target() -> None:
    assert parse_target("DNS=1.1.1.1:53") == ProbeTarget("DNS", "1.1.1.1", 53)
    assert parse_target("V6=[2001:db8::1]:443") == ProbeTarget("V6", "2001:db8::1", 443)
    assert parse_target(" Web = example.org:443 ").host == "example.org"
    for bad in ("nohost", "x=host:0", "x=host:70000", "x=bad_host!:80", "x=a b:80"):
        with pytest.raises(ValueError):
            parse_target(bad)
    with pytest.raises(ValueError):
        make_settings(network_targets="evil")


async def test_probe_success_and_refused() -> None:
    server = await asyncio.start_server(lambda r, w: w.close(), "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    ok, latency, dns_ms, error = await probe(ProbeTarget("local", "127.0.0.1", port), 2)
    assert ok and latency is not None and error is None and dns_ms is not None
    server.close()
    await server.wait_closed()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        free = s.getsockname()[1]
    # Windows retries refused connections for about 2 s before reporting them
    ok, latency, _, error = await probe(ProbeTarget("closed", "127.0.0.1", free), 5)
    assert not ok and latency is None and error == "refused"
    ok, *_, error = await probe(ProbeTarget("dns", "does-not-exist.invalid", 80), 2)
    assert not ok and error == "dns failed"


async def test_monitor_history_and_throughput() -> None:
    server = await asyncio.start_server(lambda r, w: w.close(), "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    clock = [1000.0]
    monitor = NetworkMonitor([ProbeTarget("local", "127.0.0.1", port)], 30, 2, clock=lambda: clock[0])
    monitor.sample_interfaces()
    clock[0] += 5
    monitor.sample_interfaces()
    await monitor.run_probes()
    await monitor.run_probes()  # within the interval: skipped
    overview = monitor.overview()
    assert overview.interfaces and len(overview.throughput) == 1
    assert overview.probes[0].ok and overview.probes[0].availability == 1.0 and len(overview.probes[0].history) == 1
    server.close()
    await server.wait_closed()


def test_system_overview() -> None:
    monitor = SystemMonitor()
    monitor.sample()
    overview = monitor.overview(include_processes=True)
    assert overview.cpu_count >= 1 and overview.memory_total > 0 and len(overview.history) == 1
    assert overview.processes and overview.process_count >= len(overview.processes)
    assert monitor.overview(include_processes=False).processes == []


def test_api(client: TestClient) -> None:
    login(client, VIEWER)
    assert client.get("/api/v1/network").status_code == 200
    system = client.get("/api/v1/system").json()
    assert system["processes"] == []  # administrators only
    assert client.post("/api/v1/network/probes/run", headers=XHR).status_code == 403
    stores = {s["key"]: s for s in client.get("/api/v1/system/datastores").json()}
    assert stores["postgres"]["ok"] and stores["redis"]["ok"] and stores["influx"]["ok"]
    assert int(stores["postgres"]["details"]["tables"]) >= 10
    login(client, ADMIN)
    assert client.get("/api/v1/system").json()["processes"]

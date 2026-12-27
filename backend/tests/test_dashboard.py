from __future__ import annotations

from app.models.dashboard import Telemetry
from app.services.simulator import Simulator
from fastapi.testclient import TestClient

from tests.conftest import ADMIN, VIEWER, login


def test_requires_authentication(client: TestClient) -> None:
    client.cookies.clear()
    assert client.get("/api/v1/devices").status_code == 401


def test_returns_dashboard_data_in_camel_case(client: TestClient) -> None:
    login(client, VIEWER)
    kpis = client.get("/api/v1/dashboard/kpis").json()
    assert kpis["devicesTotal"] == 24
    assert len(client.get("/api/v1/devices").json()) == 24
    assert len(client.get("/api/v1/activity").json()) == 365
    assert client.get("/api/v1/alarms").json()[0]["raisedAt"]
    assert len(client.get("/api/v1/telemetry/latest").json()["cellVoltages"]) == 4


def test_viewer_cannot_acknowledge(client: TestClient) -> None:
    headers = login(client, VIEWER)
    assert client.post("/api/v1/alarms/alm-1/ack", headers=headers).status_code == 403


def test_admin_acknowledges(client: TestClient) -> None:
    headers = login(client, ADMIN)
    res = client.post("/api/v1/alarms/alm-1/ack", headers=headers)
    assert res.status_code == 200
    assert res.json()["acknowledged"] is True and res.json()["acknowledgedBy"] == "admin"


def test_alarm_id_validation(client: TestClient) -> None:
    headers = login(client, ADMIN)
    assert client.post("/api/v1/alarms/x;drop/ack", headers=headers).status_code == 400
    assert client.post("/api/v1/alarms/alm-99999/ack", headers=headers).status_code == 404


def test_simulator_energy_balance_and_bounds() -> None:
    now = [1_768_000_000.0]
    sim = Simulator(seed=7, clock=lambda: now[0])
    for _ in range(500):
        now[0] += 1
        t = sim.tick()
        Telemetry.model_validate(t.model_dump())
        assert abs(t.pv_power_kw + t.grid_power_kw - t.battery_power_kw - t.load_power_kw) < 0.05


def test_simulator_is_deterministic() -> None:
    assert Simulator(seed=3, clock=lambda: 0).devices() == Simulator(seed=3, clock=lambda: 0).devices()


def test_acknowledge_is_idempotent() -> None:
    sim = Simulator(seed=5, clock=lambda: 0)
    assert sim.acknowledge("alm-1", "alice").acknowledged_by == "alice"  # type: ignore[union-attr]
    assert sim.acknowledge("alm-1", "bob").acknowledged_by == "alice"  # type: ignore[union-attr]

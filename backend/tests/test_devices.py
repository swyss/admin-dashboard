"""Device manager: inventory rules, roles, control, actions, pairing and audit log."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from app.context import AppContext
from app.main import create_app
from app.services.devices import DeviceService, validate_config
from fastapi.testclient import TestClient

from tests.conftest import ADMIN, VIEWER, XHR, login, make_context, make_settings

CONTROLLER = {"username": "ctrl", "password": "controller-password"}
API = "/api/v1/automation"


@pytest.fixture
def ctx() -> AppContext:
    settings = make_settings()
    return make_context(settings)


@pytest.fixture
def client(ctx: AppContext) -> Iterator[TestClient]:
    with TestClient(create_app(ctx.settings, ctx, start_simulator=False)) as c:
        login(c, ADMIN)
        c.post(
            "/api/v1/users",
            json={"username": "ctrl", "displayName": "Ctrl", "role": "controller", "password": CONTROLLER["password"]},
            headers=XHR,
        )
        yield c


def by_name(client: TestClient, name: str) -> dict[str, Any]:
    device: dict[str, Any] = next(d for d in client.get(f"{API}/devices").json() if d["name"] == name)
    return device


def test_demo_devices_and_summary(client: TestClient) -> None:
    devices = client.get(f"{API}/devices").json()
    assert len(devices) == 12
    zigbee = by_name(client, "Zigbee Koordinator")
    assert zigbee["kind"] == "gateway" and zigbee["children"] == 3
    assert by_name(client, "Infodisplay Flur")["status"] == "offline"
    summary = client.get(f"{API}/summary").json()
    assert summary["total"] == 12 and summary["offline"] == 1 and summary["byKind"]["gateway"] == 3


def test_schema_and_config_validation(client: TestClient) -> None:
    schema = client.get(f"{API}/schema").json()
    assert {f["key"] for f in schema["viewer"]} >= {"dashboard", "brightness"}
    panel = by_name(client, "Wandpanel Küche")
    url = f"{API}/devices/{panel['id']}"
    assert client.patch(url, json={"config": {"brightness": 40}}, headers=XHR).json()["config"]["brightness"] == 40
    for bad in ({"brightness": 140}, {"dashboard": "secret"}, {"unknown": 1}, {"brightness": "high"}):
        res = client.patch(url, json={"config": bad}, headers=XHR)
        assert res.status_code == 400, bad
    assert validate_config("sensor", {"offset": 1})["offset"] == 1.0


def test_gateway_rules(client: TestClient) -> None:
    zigbee = by_name(client, "Zigbee Koordinator")
    knx = by_name(client, "KNX IP Router")
    base = {"name": "Neu", "kind": "sensor", "protocol": "zigbee"}
    assert client.post(f"{API}/devices", json=base, headers=XHR).json()["error"]["code"] == "GATEWAY_REQUIRED"
    res = client.post(f"{API}/devices", json={**base, "gatewayId": knx["id"]}, headers=XHR)
    assert res.json()["error"]["code"] == "PROTOCOL_MISMATCH"
    res = client.post(f"{API}/devices", json={**base, "gatewayId": zigbee["id"]}, headers=XHR)
    assert res.status_code == 201 and res.json()["config"]["report_interval"] == 60
    lamp = by_name(client, "Stehlampe")
    res = client.patch(f"{API}/devices/{zigbee['id']}", json={"gatewayId": knx["id"]}, headers=XHR)
    assert res.status_code == 400
    # Deleting a gateway detaches its devices
    assert client.delete(f"{API}/devices/{zigbee['id']}", headers=XHR).status_code == 204
    assert by_name(client, "Stehlampe")["gatewayId"] is None and lamp["gatewayId"] == zigbee["id"]


def test_roles(client: TestClient) -> None:
    lamp = by_name(client, "Stehlampe")
    login(client, VIEWER)
    assert client.get(f"{API}/devices").status_code == 200
    assert client.post(f"{API}/devices/{lamp['id']}/control", json={"on": True}, headers=XHR).status_code == 403
    login(client, CONTROLLER)
    res = client.post(f"{API}/devices/{lamp['id']}/control", json={"on": True, "level": 80}, headers=XHR)
    assert res.status_code == 200 and res.json()["state"]["on"] is True and res.json()["state"]["level"] == 80
    assert client.patch(f"{API}/devices/{lamp['id']}", json={"name": "x"}, headers=XHR).status_code == 403
    assert client.post(f"{API}/pairing", json={"gatewayId": 1}, headers=XHR).status_code == 403


def test_control_rules(client: TestClient) -> None:
    sensor = by_name(client, "Wohnzimmer Klima")
    offline = by_name(client, "Infodisplay Flur")
    lamp = by_name(client, "Stehlampe")
    assert client.post(f"{API}/devices/{sensor['id']}/control", json={"on": True}, headers=XHR).status_code == 409
    assert client.post(f"{API}/devices/{offline['id']}/control", json={"on": True}, headers=XHR).status_code == 409
    assert client.post(f"{API}/devices/{lamp['id']}/control", json={"level": 101}, headers=XHR).status_code == 400
    assert client.post(f"{API}/devices/{lamp['id']}/control", json={}, headers=XHR).status_code == 400
    client.patch(f"{API}/devices/{lamp['id']}", json={"config": {"max_level": 50}}, headers=XHR)
    res = client.post(f"{API}/devices/{lamp['id']}/control", json={"level": 90}, headers=XHR)
    assert res.json()["state"]["level"] == 50


def test_actions_and_simulation(ctx: AppContext, client: TestClient) -> None:
    lamp = by_name(client, "Stehlampe")
    url = f"{API}/devices/{lamp['id']}/actions"
    res = client.post(url, json={"action": "firmware-update"}, headers=XHR)
    assert res.json()["status"] == "updating"
    assert client.post(url, json={"action": "restart"}, headers=XHR).json()["error"]["code"] == "DEVICE_BUSY"
    # Simulation finishes the update after the phase duration
    service: DeviceService = ctx.devices
    real_clock = service._clock
    service._clock = lambda: real_clock() + 60
    service.tick()
    service._clock = real_clock
    updated = by_name(client, "Stehlampe")
    assert updated["status"] == "online" and updated["firmware"] == "2.3.088"
    events = client.get(f"{API}/events", params={"deviceId": lamp["id"]}).json()
    assert [e["action"] for e in events][:2] == ["firmware-update", "firmware-update"]
    assert events[0]["actor"] == "system" and events[1]["actor"] == "admin"


def test_pairing_flow(client: TestClient) -> None:
    zigbee = by_name(client, "Zigbee Koordinator")
    sensor = by_name(client, "Wohnzimmer Klima")
    assert client.post(f"{API}/pairing", json={"gatewayId": sensor["id"]}, headers=XHR).status_code == 409
    session = client.post(f"{API}/pairing", json={"gatewayId": zigbee["id"], "durationSeconds": 60}, headers=XHR).json()
    assert session["gatewayName"] == "Zigbee Koordinator" and len(session["candidates"]) == 3
    candidate = session["candidates"][0]
    url = f"{API}/pairing/{zigbee['id']}/accept"
    res = client.post(url, json={"candidateId": candidate["id"], "name": "Neuer Sensor", "room": "Bad"}, headers=XHR)
    assert res.status_code == 201 and res.json()["gatewayId"] == zigbee["id"] and res.json()["state"]["rssi"] < 0
    assert client.post(url, json={"candidateId": candidate["id"], "name": "x"}, headers=XHR).status_code == 404
    assert len(client.get(f"{API}/pairing/{zigbee['id']}").json()["candidates"]) == 2
    assert client.delete(f"{API}/pairing/{zigbee['id']}", headers=XHR).status_code == 204
    assert client.get(f"{API}/pairing/{zigbee['id']}").status_code == 404


def test_disable_device(client: TestClient) -> None:
    lamp = by_name(client, "Stehlampe")
    res = client.patch(f"{API}/devices/{lamp['id']}", json={"enabled": False}, headers=XHR)
    assert res.json()["status"] == "disabled"
    assert (
        client.post(f"{API}/devices/{lamp['id']}/actions", json={"action": "identify"}, headers=XHR).status_code == 409
    )

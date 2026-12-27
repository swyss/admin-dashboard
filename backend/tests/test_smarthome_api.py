"""Smart home API: roles, commands, connection flows, encrypted credentials."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from app.context import AppContext
from app.main import create_app
from app.services.db import smarthome_credentials
from app.services.smarthome import setup
from app.services.smarthome.base import Placeholder, TokenSet
from app.services.smarthome.demo import DemoConnector
from app.services.smarthome.setup import build_connectors
from fastapi.testclient import TestClient
from sqlalchemy import select

from tests.conftest import ADMIN, VIEWER, XHR, login, make_context, make_settings

API = "/api/v1/smarthome"
CONTROLLER = {"username": "ctrl", "password": "controller-password"}
KEY = "s" * 40
PROJECT = "2f6989ca-c756-4625-8cdc-d5b1edfb2dcd"
ORIGIN = "http://testserver"
CALLBACK = f"{ORIGIN}/api/v1/smarthome/oauth/callback"


@pytest.fixture
def app_client() -> Iterator[tuple[TestClient, AppContext]]:
    settings = make_settings(
        settings_secret_key=KEY,
        smarthome_demo_enabled=True,
        google_sdm_project_id=PROJECT,
        google_client_id="client.apps.googleusercontent.com",
        google_client_secret="google-secret",
    )
    ctx = make_context(settings)
    with TestClient(create_app(settings, ctx, start_simulator=False)) as client:
        login(client, ADMIN)
        client.post(
            "/api/v1/users",
            json={"username": "ctrl", "displayName": "Ctrl", "role": "controller", "password": CONTROLLER["password"]},
            headers=XHR,
        )
        # No network in tests: connections rebuild to the demo connector plus placeholders
        ctx.smarthome.factory = lambda: [Placeholder("hue", "unconfigured"), DemoConnector(60)]
        yield client, ctx


def post(client: TestClient, path: str, body: dict[str, Any] | None = None, **headers: str) -> Any:
    return client.post(f"{API}{path}", json=body, headers={**XHR, **headers})


def test_state_lists_connectors_and_demo_devices(app_client: tuple[TestClient, AppContext]) -> None:
    client, _ctx = app_client
    login(client, VIEWER)
    state = client.get(API).json()
    vendors = {c["vendor"]: c["state"] for c in state["connectors"]}
    assert vendors == {
        "hue": "unconfigured",
        "smartthings": "unconfigured",
        "google": "auth_required",
        "demo": "connecting",
    }
    assert len(state["devices"]) == 13 and len(state["scenes"]) == 4
    assert post(client, "/devices/demo:floor/command", {"type": "on"}).status_code == 403


def test_roles_and_validation(app_client: tuple[TestClient, AppContext]) -> None:
    client, _ctx = app_client
    login(client, CONTROLLER)
    res = post(client, "/devices/demo:floor/command", {"type": "brightness", "value": 30})
    assert res.status_code == 200 and res.json()["state"]["brightness"] == 30
    assert post(client, "/devices/demo:door/command", {"type": "unlock"}).status_code == 403  # admins only
    assert post(client, "/devices/demo:door/command", {"type": "lock"}).status_code == 200
    for body in (
        {"type": "brightness", "value": 140},
        {"type": "color", "value": "red"},
        {"type": "on", "value": 1},
        {"type": "thermostat_mode", "value": "turbo"},
    ):
        assert post(client, "/devices/demo:strip/command", body).status_code == 400, body
    assert post(client, "/devices/demo%2F..%2Fx/command", {"type": "on"}).status_code in (400, 404)
    assert post(client, "/rooms/demo:living/command", {"type": "brightness", "value": 20}).status_code == 204
    assert post(client, "/scenes/demo:night/activate").status_code == 204
    assert post(client, "/hue/pair", {"host": "192.168.1.2"}).status_code == 403  # connections: admins
    login(client, ADMIN)
    assert post(client, "/devices/demo:door/command", {"type": "unlock"}).json()["state"]["lock"] == "unlocked"
    activity = client.get(API).json()["activity"]
    assert activity[0]["user"] == "admin" and activity[0]["action"] == "unlock"


def test_offline_devices_reject_commands(app_client: tuple[TestClient, AppContext]) -> None:
    client, ctx = app_client
    demo = ctx.smarthome.connector("demo")
    assert demo is not None
    demo.devices["demo:floor"].online = False
    assert post(client, "/devices/demo:floor/command", {"type": "on"}).json()["error"]["code"] == "DEVICE_OFFLINE"


def test_hue_pairing_stores_encrypted_credentials(
    app_client: tuple[TestClient, AppContext], monkeypatch: pytest.MonkeyPatch
) -> None:
    client, ctx = app_client

    async def fake_pair(host: str, transport: object = None) -> dict[str, Any]:
        return {"host": host, "bridge_id": "001788fffe123456", "certificate": "PEM", "app_key": "secret-app-key"}

    monkeypatch.setattr("app.api.smarthome.hue.pair_bridge", fake_pair)
    res = post(client, "/hue/pair", {"host": "192.168.1.2"})
    assert res.status_code == 200 and res.json()["bridgeId"] == "001788fffe123456"
    with ctx.database.begin() as conn:
        row = conn.execute(select(smarthome_credentials)).one()
    assert row.vendor == "hue" and "secret-app-key" not in row.secret
    assert ctx.smarthome_credentials.get("hue")["app_key"] == "secret-app-key"  # type: ignore[index]
    assert post(client, "/hue/pair", {"host": "bad host/x"}).status_code == 400

    # The real factory: an unusable stored certificate means "pair again", not a crash
    connectors = build_connectors(ctx.settings, ctx.smarthome_credentials)
    assert connectors[0].status().state == "error" and "pair" in (connectors[0].message or "")

    assert client.delete(f"{API}/connections/hue", headers=XHR).status_code == 200
    assert ctx.smarthome_credentials.get("hue") is None


def test_oauth_flow_with_callback(app_client: tuple[TestClient, AppContext], monkeypatch: pytest.MonkeyPatch) -> None:
    client, ctx = app_client
    exchanged: list[tuple[str, str, str]] = []

    async def fake_exchange(
        settings: object, vendor: str, code: str, redirect_uri: str, transport: object = None
    ) -> TokenSet:
        exchanged.append((vendor, code, redirect_uri))
        return TokenSet("access", "refresh-token-value", 2_000_000_000)

    monkeypatch.setattr(setup, "exchange_code", fake_exchange)

    # The redirect URI must be this page's callback
    bad = post(
        client,
        "/oauth/google/start",
        {"redirectUri": "https://evil.test/api/v1/smarthome/oauth/callback"},
        origin=ORIGIN,
    )
    assert bad.status_code == 400
    start = post(client, "/oauth/google/start", {"redirectUri": CALLBACK}, origin=ORIGIN).json()
    assert start["authorizeUrl"].startswith(f"https://nestservices.google.com/partnerconnections/{PROJECT}/auth?")
    # SmartThings has no OAuth client configured
    assert post(client, "/oauth/smartthings/start", {"redirectUri": CALLBACK}, origin=ORIGIN).status_code == 409

    res = client.get(f"{API}/oauth/callback", params={"state": start["state"], "code": "4/abc"}, follow_redirects=False)
    assert res.status_code == 303 and res.headers["location"] == "/smarthome?tab=connections&connected=google"
    assert exchanged == [("google", "4/abc", CALLBACK)]
    assert ctx.smarthome_credentials.get("google")["refresh_token"] == "refresh-token-value"  # type: ignore[index]

    # A replayed or foreign state is rejected
    again = client.get(f"{API}/oauth/callback", params={"state": start["state"], "code": "x"}, follow_redirects=False)
    assert again.headers["location"].endswith("error=OAUTH_STATE")
    login(client, VIEWER)
    assert client.get(f"{API}/oauth/callback", params={"state": "a" * 30, "code": "x"}).status_code == 403


def test_manual_code_flow(app_client: tuple[TestClient, AppContext], monkeypatch: pytest.MonkeyPatch) -> None:
    client, ctx = app_client

    async def fake_exchange(*_args: object, **_kwargs: object) -> TokenSet:
        return TokenSet("a", "r", 2_000_000_000)

    monkeypatch.setattr(setup, "exchange_code", fake_exchange)
    assert post(client, "/oauth/google/start?manual=true", {"redirectUri": "http://example.com/x"}).status_code == 400
    start = post(client, "/oauth/google/start?manual=true", {"redirectUri": "https://www.google.com"}).json()
    res = post(client, "/oauth/code", {"state": start["state"], "code": "4/0AeanS0abc"})
    assert res.status_code == 200
    assert ctx.smarthome_credentials.get("google") is not None


def test_connections_need_the_settings_key() -> None:
    settings = make_settings()
    ctx = make_context(settings)
    with TestClient(create_app(settings, ctx, start_simulator=False)) as client:
        login(client, ADMIN)
        res = post(client, "/hue/pair", {"host": "192.168.1.2"})
        assert res.status_code == 409 and res.json()["error"]["code"] == "SECRETS_DISABLED"


def test_settings_page_lists_smart_home(app_client: tuple[TestClient, AppContext]) -> None:
    client, _ctx = app_client
    state = client.get("/api/v1/settings").json()
    section = next(s for s in state["sections"] if s["id"] == "smarthome")
    keys = [f["key"] for f in section["fields"]]
    assert "SMARTTHINGS_TOKEN" in keys and "GOOGLE_CLIENT_SECRET" in keys
    assert {i["id"] for i in state["integrations"]} >= {"smarthome-hue", "smarthome-smartthings", "smarthome-google"}
    assert (
        client.put(
            "/api/v1/settings", json={"values": {"GOOGLE_SDM_PROJECT_ID": "not-a-uuid"}}, headers=XHR
        ).status_code
        == 400
    )

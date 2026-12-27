"""Settings page: validation, live apply, encrypted secrets, audit and component defaults."""

from __future__ import annotations

import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from app.core.errors import AppError
from app.main import create_app
from app.services.db import app_settings
from app.services.settings import SettingsService
from fastapi.testclient import TestClient
from sqlalchemy import select

from tests.conftest import ADMIN, VIEWER, XHR, login, make_context, make_settings

KEY = "k" * 40
URL = "/api/v1/settings"


def field(state: dict[str, Any], key: str) -> dict[str, Any]:
    found: dict[str, Any] = next(f for s in state["sections"] for f in s["fields"] if f["key"] == key)
    return found


def put(client: TestClient, values: dict[str, Any]) -> Any:
    return client.put(URL, json={"values": values}, headers=XHR)


@pytest.fixture
def app_client() -> Iterator[tuple[TestClient, Any]]:
    settings = make_settings(settings_secret_key=KEY, git_allow_local_remotes=True)
    ctx = make_context(settings)
    with TestClient(create_app(settings, ctx, start_simulator=False)) as c:
        login(c, ADMIN)
        yield c, ctx


def test_only_administrators_see_the_settings(app_client: tuple[TestClient, Any]) -> None:
    client, _ctx = app_client
    login(client, VIEWER)
    assert client.get(URL).status_code == 403
    assert put(client, {"PROCESS_TIME_FACTOR": 5}).status_code == 403
    assert client.get(f"{URL}/components").status_code == 200  # needed to render the components
    assert client.put(f"{URL}/components/RadialGauge", json={"values": {}}, headers=XHR).status_code == 403


def test_read_model_lists_sections_sources_and_bounds(app_client: tuple[TestClient, Any]) -> None:
    client, _ctx = app_client
    state = client.get(URL).json()
    assert [s["id"] for s in state["sections"]] == [
        "homeassistant",
        "weather",
        "network",
        "git",
        "smarthome",
        "process",
        "dashboard",
    ]
    factor = field(state, "PROCESS_TIME_FACTOR")
    assert (factor["min"], factor["max"], factor["source"], factor["live"]) == (1, 60, "default", True)
    assert field(state, "GIT_SYNC_INTERVAL_SECONDS")["source"] == "env"  # set by make_settings
    assert field(state, "HA_TOKEN")["value"] is None
    assert state["secretsWritable"] is True
    assert {i["id"] for i in state["integrations"]} >= {"homeassistant", "network", "git-notes", "process"}
    infra = {i["key"]: i["value"] for i in state["infrastructure"]}
    assert "@" not in infra["DATABASE_URL"] and ":" in infra["DATABASE_URL"]  # no credentials
    assert infra["SETTINGS_SECRET_KEY"] == "set"


def test_live_apply_reset_and_audit(app_client: tuple[TestClient, Any]) -> None:
    client, ctx = app_client
    res = put(
        client, {"PROCESS_TIME_FACTOR": 25, "NETWORK_TARGETS": ["NAS=192.168.1.20:445"], "LEDGER_CURRENCY": "EUR"}
    )
    assert res.status_code == 200, res.text
    state = res.json()
    assert field(state, "PROCESS_TIME_FACTOR")["source"] == "ui"
    assert ctx.process.config.time_factor == 25
    assert ctx.network.probe_summary() == (0, 1)
    assert ctx.settings.ledger_currency == "EUR"

    res = put(client, {"PROCESS_TIME_FACTOR": None})
    assert field(res.json(), "PROCESS_TIME_FACTOR")["value"] == 10
    assert ctx.process.config.time_factor == 10

    events = client.get(f"{URL}/events").json()
    assert events[0]["action"] == "reset" and events[0]["keys"] == ["PROCESS_TIME_FACTOR"]
    assert events[1]["keys"] == ["LEDGER_CURRENCY", "NETWORK_TARGETS", "PROCESS_TIME_FACTOR"]


def test_validation_uses_the_settings_model(app_client: tuple[TestClient, Any]) -> None:
    client, ctx = app_client
    res = put(client, {"WEATHER_LATITUDE": 200})
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "INVALID_SETTINGS"
    assert "WEATHER_LATITUDE" in res.json()["error"]["message"]
    assert put(client, {"NETWORK_TARGETS": ["no port"]}).status_code == 400
    assert put(client, {"HA_URL": "http://ha.local:8123"}).status_code == 400  # token missing
    assert put(client, {"DATABASE_URL": "postgresql://evil"}).json()["error"]["code"] == "UNKNOWN_SETTING"
    assert put(client, {"weather_latitude": 1}).status_code == 400  # key pattern
    assert put(client, {"PROCESS_TIME_FACTOR": {"nested": 1}}).status_code == 400
    assert ctx.settings.weather_latitude == pytest.approx(47.3769)  # nothing applied


def test_secrets_are_encrypted_and_never_returned(app_client: tuple[TestClient, Any]) -> None:
    client, ctx = app_client
    res = put(client, {"HA_URL": "http://ha.local:8123", "HA_TOKEN": "super-secret-token"})
    assert res.status_code == 200, res.text
    assert "super-secret-token" not in res.text
    token = field(res.json(), "HA_TOKEN")
    assert token["isSet"] is True and token["value"] is None and token["source"] == "ui"
    assert ctx.settings.home_assistant_enabled
    with ctx.database.begin() as conn:
        row = conn.execute(select(app_settings).where(app_settings.c.key == "HA_TOKEN")).one()
    assert row.value is None and "super-secret-token" not in row.secret
    events = client.get(f"{URL}/events").text
    assert "super-secret-token" not in events

    # Another key cannot decrypt: the stored secret is ignored, not used
    other = SettingsService(ctx.database, make_settings(settings_secret_key="x" * 40))
    assert "HA_TOKEN" not in other.load_overrides()
    assert SettingsService(ctx.database, make_settings(settings_secret_key=KEY)).load_overrides()["HA_TOKEN"] == (
        "super-secret-token"
    )
    put(client, {"HA_URL": None, "HA_TOKEN": None})
    assert not ctx.settings.home_assistant_enabled


def test_secrets_need_the_key() -> None:
    settings = make_settings()
    ctx = make_context(settings)
    with TestClient(create_app(settings, ctx, start_simulator=False)) as client:
        login(client, ADMIN)
        res = put(client, {"NOTES_REPO_TOKEN": "abc"})
        assert res.status_code == 409 and res.json()["error"]["code"] == "SECRETS_DISABLED"
        assert client.get(URL).json()["secretsWritable"] is False


def test_restart_only_keys_are_flagged(app_client: tuple[TestClient, Any]) -> None:
    client, _ctx = app_client
    state = put(client, {"TELEMETRY_INTERVAL_MS": 2000}).json()
    assert state["restartRequired"] == ["TELEMETRY_INTERVAL_MS"]
    assert field(state, "TELEMETRY_INTERVAL_MS")["restartPending"] is True
    state = put(client, {"TELEMETRY_INTERVAL_MS": None}).json()
    assert state["restartRequired"] == []


def test_repository_remote_is_switched_live(app_client: tuple[TestClient, Any], tmp_path: Path) -> None:
    client, ctx = app_client
    remote = tmp_path / "notes.git"
    subprocess.run(["git", "init", "-q", "--bare", "--initial-branch=main", str(remote)], check=True)
    res = put(client, {"NOTES_REPO_URL": str(remote)})
    assert res.status_code == 200, res.text
    repo = ctx.repos.get("notes")
    assert repo.config.url == str(remote)
    origin = subprocess.run(
        ["git", "-C", str(repo.config.path), "remote", "get-url", "origin"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert origin.stdout.strip() == str(remote)


def test_stored_overrides_are_applied_at_startup() -> None:
    settings = make_settings(settings_secret_key=KEY)
    ctx = make_context(settings)
    with TestClient(create_app(settings, ctx, start_simulator=False)) as client:
        login(client, ADMIN)
        assert put(client, {"PROCESS_HOLD_SECONDS": 300, "TELEMETRY_INTERVAL_MS": 500}).status_code == 200

    # New process, same database (not cleaned)
    again = make_context(settings, database=ctx.database)
    with TestClient(create_app(settings, again, start_simulator=False)) as client:
        assert again.process.config.hold_seconds == 300
        assert again.settings.telemetry_interval_ms == 500
        login(client, ADMIN)
        assert client.get(URL).json()["restartRequired"] == []  # started with it


def test_invalid_stored_values_are_skipped() -> None:
    settings = make_settings()
    ctx = make_context(settings)
    service = ctx.config
    effective, accepted = service.compose_tolerant({"PROCESS_TIME_FACTOR": 999, "PROCESS_HOLD_SECONDS": 60})
    assert accepted == {"PROCESS_HOLD_SECONDS": 60}
    assert effective.process_time_factor == 10
    with pytest.raises(AppError):
        service.compose({"PROCESS_TIME_FACTOR": 999})


def test_component_defaults(app_client: tuple[TestClient, Any]) -> None:
    client, _ctx = app_client
    url = f"{URL}/components"
    res = client.put(
        f"{url}/RadialGauge", json={"values": {"color": "success", "size": 220, "animated": False}}, headers=XHR
    )
    assert res.status_code == 200, res.text
    client.put(f"{url}/TankLevel", json={"values": {"unit": "m³"}}, headers=XHR)
    assert client.get(url).json() == {
        "RadialGauge": {"animated": False, "color": "success", "size": 220},
        "TankLevel": {"unit": "m³"},
    }
    # Replace: props not sent are removed; empty map removes the component
    client.put(f"{url}/RadialGauge", json={"values": {"size": 180}}, headers=XHR)
    client.put(f"{url}/TankLevel", json={"values": {}}, headers=XHR)
    assert client.get(url).json() == {"RadialGauge": {"size": 180}}

    bad = [
        ("radialGauge", {"size": 1}),  # component name
        ("RadialGauge", {"Size": 1}),  # prop name
        ("RadialGauge", {"size": {"x": 1}}),  # nested value
        ("RadialGauge", {"label": "a\nb"}),  # control character
        ("RadialGauge", {"label": "x" * 121}),
    ]
    for name, values in bad:
        assert client.put(f"{url}/{name}", json={"values": values}, headers=XHR).status_code == 400, (name, values)

    assert client.delete(url, headers=XHR).status_code == 204
    assert client.get(url).json() == {}
    keys = [e["keys"] for e in client.get(f"{URL}/events").json() if e["scope"] == "components"]
    assert keys[0] == ["*"]

"""Smart home connectors against recorded vendor payloads (no network, no data stores)."""

from __future__ import annotations

import asyncio
import datetime as dt
import http.server
import json
import ssl
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from app.core.errors import AppError
from app.models.smarthome import Command, RoomCommand
from app.services.smarthome import color, google, hue, smartthings
from app.services.smarthome.base import OAuthClient, TokenKeeper, TokenSet, VendorAuthError, VendorError
from app.services.smarthome.demo import DemoConnector
from app.services.smarthome.hub import SmartHomeHub
from app.services.smarthome.setup import check_redirect_uri
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from tests.smarthome_fixtures import GOOGLE_DEVICES, HUE_RESOURCES, PROJECT, ST_DEVICES, ST_STATUS

Handler = Any


def run(coro: Any) -> Any:
    return asyncio.run(coro)


class Recorder:
    """httpx mock transport that records requests and answers from a handler."""

    def __init__(self, handler: Handler) -> None:
        self.requests: list[httpx.Request] = []
        self._handler = handler
        self.transport = httpx.MockTransport(self._handle)

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        result = self._handler(request)
        return result if isinstance(result, httpx.Response) else httpx.Response(200, json=result)

    def bodies(self, method: str = "PUT") -> list[tuple[str, Any]]:
        return [(r.url.path, json.loads(r.content or b"null")) for r in self.requests if r.method == method]


# -----------------------------------------------------------------------------
# Colours
# -----------------------------------------------------------------------------
def test_colour_conversions_round_trip() -> None:
    for value in ("#ff0000", "#00ff00", "#2040ff", "#ffb46b"):
        x, y = color.hex_to_xy(value)
        back = color.hex_to_rgb(color.xy_to_hex(x, y))
        original = color.hex_to_rgb(value)
        # Same hue/chroma (xy carries no brightness): channels match after normalisation
        peak = max(original)
        assert all(abs(a - b / 1 * peak / max(back)) < 0.03 for a, b in zip(original, back, strict=True))
    assert color.hex_to_xy("#000000") == (0.3127, 0.329)
    hs = color.hex_to_rgb(color.hs_to_hex(*color.hex_to_hs("#ff8000")))
    assert all(abs(a - b) <= 2 / 255 for a, b in zip(hs, color.hex_to_rgb("#ff8000"), strict=True))  # 0.1 steps
    assert color.kelvin_to_mirek(2700) == 370 and color.mirek_to_kelvin(370) == 2703


# -----------------------------------------------------------------------------
# Hue
# -----------------------------------------------------------------------------
def hue_connector(handler: Handler) -> tuple[hue.HueConnector, Recorder]:
    recorder = Recorder(handler)
    connector = hue.HueConnector("192.168.1.2", "app-key", "", "001788fffe", 60, transport=recorder.transport)
    return connector, recorder


def hue_ok(request: httpx.Request) -> Any:
    if request.url.path == "/clip/v2/resource":
        return {"errors": [], "data": HUE_RESOURCES}
    return {"errors": [], "data": [{"rid": "x", "rtype": "light"}]}


def test_hue_normalizes_devices_rooms_and_scenes() -> None:
    connector, recorder = hue_connector(hue_ok)
    run(connector.refresh())
    assert recorder.requests[0].headers["hue-application-key"] == "app-key"
    devices = connector.devices
    assert set(devices) == {"hue:dev-lamp", "hue:dev-plug", "hue:dev-motion"}  # no bridge, no button
    lamp = devices["hue:dev-lamp"]
    assert (lamp.kind, lamp.room, lamp.online) == ("light", "Wohnzimmer", True)
    assert lamp.state.on and lamp.state.brightness == 63.4 and lamp.state.color_temp == 2703
    assert (lamp.state.color_temp_min, lamp.state.color_temp_max) == (2000, 6536)
    assert lamp.state.color is None  # colour temperature mode
    assert lamp.capabilities == ["on", "off", "brightness", "color_temp", "color"]
    plug = devices["hue:dev-plug"]
    assert (plug.kind, plug.online, plug.capabilities) == ("plug", False, ["on", "off"])
    sensor = devices["hue:dev-motion"]
    assert sensor.kind == "sensor" and sensor.room is None
    assert (sensor.state.motion, sensor.state.temperature, sensor.state.battery) == (True, 19.9, 77)
    assert sensor.state.illuminance == pytest.approx(100.0, rel=0.01)
    living = connector.rooms["hue:room-living"]
    assert living.grouped and living.device_ids == ["hue:dev-lamp", "hue:dev-plug"]
    assert connector.rooms["hue:zone-tv"].device_ids == ["hue:dev-lamp"]
    scene = connector.scenes["hue:scene-relax"]
    assert scene.room == "Wohnzimmer" and len(scene.colors) == 2 and all(c.startswith("#") for c in scene.colors)


def test_hue_commands_and_throttled_groups() -> None:
    connector, recorder = hue_connector(hue_ok)
    run(connector.refresh())
    lamp = connector.devices["hue:dev-lamp"]

    async def go() -> None:
        await connector.execute(lamp, Command(type="brightness", value=40))
        await connector.execute(lamp, Command(type="color", value="#ff0000"))
        await connector.execute(lamp, Command(type="color_temp", value=9000))  # clamped to mirek_minimum
        await connector.execute(lamp, Command(type="brightness", value=0))
        await connector.room_command(connector.rooms["hue:room-living"], RoomCommand(type="off"))
        await connector.activate_scene(connector.scenes["hue:scene-relax"])

    run(go())
    puts = recorder.bodies()
    assert puts[0] == ("/clip/v2/resource/light/light-lamp", {"on": {"on": True}, "dimming": {"brightness": 40.0}})
    assert puts[1][1]["color"]["xy"] == {"x": 0.6401, "y": 0.33}
    assert puts[2][1]["color_temperature"] == {"mirek": 153}
    assert puts[3][1] == {"on": {"on": False}}
    assert puts[4] == ("/clip/v2/resource/grouped_light/group-living", {"on": {"on": False}})
    assert puts[5] == ("/clip/v2/resource/scene/scene-relax", {"recall": {"action": "active"}})
    # Optimistic cache update
    assert connector.devices["hue:dev-lamp"].state.on is False
    with pytest.raises(AppError):
        run(connector.execute(connector.devices["hue:dev-plug"], Command(type="brightness", value=10)))


def test_hue_events_patch_the_cache() -> None:
    connector, _ = hue_connector(hue_ok)
    run(connector.refresh())
    connector.apply_events(
        [
            {"type": "update", "data": [{"id": "light-lamp", "type": "light", "on": {"on": False}}]},
            {
                "type": "update",
                "data": [{"id": "motion-1", "type": "motion", "motion": {"motion_report": {"motion": False}}}],
            },
            {"type": "delete", "data": [{"id": "dev-plug", "type": "device"}]},
        ]
    )
    assert connector.devices["hue:dev-lamp"].state.on is False
    assert connector.devices["hue:dev-lamp"].state.brightness == 63.4  # untouched fields stay
    assert connector.devices["hue:dev-motion"].state.motion is False
    assert "hue:dev-plug" not in connector.devices


def test_hue_errors() -> None:
    connector, _ = hue_connector(lambda r: httpx.Response(403, json=[{"error": {"type": 1}}]))
    with pytest.raises(VendorAuthError):
        run(connector.refresh())
    connector, _ = hue_connector(lambda r: {"errors": [{"description": "device unreachable"}], "data": []})
    with pytest.raises(VendorError, match="device unreachable"):
        run(connector.refresh())


def test_hue_pairing() -> None:
    def link_not_pressed(request: httpx.Request) -> Any:
        if request.url.path == "/api/0/config":
            return {"bridgeid": "001788FFFE123456", "name": "Hue"}
        return [{"error": {"type": 101, "description": "link button not pressed"}}]

    with pytest.raises(AppError) as err:
        run(hue.pair_bridge("192.168.1.2", transport=Recorder(link_not_pressed).transport))
    assert err.value.code == "LINK_BUTTON"

    def pressed(request: httpx.Request) -> Any:
        if request.url.path == "/api/0/config":
            return {"bridgeid": "001788FFFE123456", "name": "Hue"}
        body = json.loads(request.content)
        assert body == {"devicetype": "modular-admin#server", "generateclientkey": True}
        return [{"success": {"username": "new-app-key", "clientkey": "C1"}}]

    data = run(hue.pair_bridge("192.168.1.2", transport=Recorder(pressed).transport))
    assert (data["app_key"], data["client_key"], data["bridge_id"]) == ("new-app-key", "C1", "001788fffe123456")


def test_bridge_must_be_local() -> None:
    hue.check_local_host("127.0.0.1")
    hue.check_local_host("192.168.1.20")
    with pytest.raises(AppError) as err:
        hue.check_local_host("8.8.8.8")
    assert err.value.code == "HOST_NOT_LOCAL"


# -- Certificate pinning against a real TLS server --------------------------------
def _certificate(tmp: Path, name: str) -> tuple[Path, Path, str]:
    key = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
    now = dt.datetime.now(dt.UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(days=1))
        .not_valid_after(now + dt.timedelta(days=30))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    pem = cert.public_bytes(serialization.Encoding.PEM).decode()
    cert_file, key_file = tmp / f"{name}.pem", tmp / f"{name}.key"
    cert_file.write_text(pem)
    key_file.write_bytes(
        key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    )
    return cert_file, key_file, pem


@pytest.fixture
def tls_bridge(tmp_path: Path) -> Iterator[tuple[int, str, str]]:
    cert_file, key_file, pem = _certificate(tmp_path, "001788fffe123456")
    _, _, other_pem = _certificate(tmp_path, "attacker")

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            body = json.dumps({"errors": [], "data": []}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args: object) -> None:
            return

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert_file, key_file)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_address[1], pem, other_pem
    finally:
        server.shutdown()


def test_pinned_certificate_is_the_only_trusted_one(tls_bridge: tuple[int, str, str]) -> None:
    port, pem, other_pem = tls_bridge
    fetched = hue.fetch_certificate("127.0.0.1", port)
    assert x509.load_pem_x509_certificate(fetched.encode()) == x509.load_pem_x509_certificate(pem.encode())

    async def get(certificate: str) -> int:
        async with httpx.AsyncClient(verify=hue.pinned_context(certificate), timeout=5) as http:
            return (await http.get(f"https://127.0.0.1:{port}/clip/v2/resource")).status_code

    assert run(get(fetched)) == 200
    with pytest.raises(httpx.ConnectError):
        run(get(other_pem))  # another certificate: handshake fails before the request is sent


# -----------------------------------------------------------------------------
# SmartThings
# -----------------------------------------------------------------------------
def st_handler(request: httpx.Request) -> Any:
    path = request.url.path.removeprefix("/v1")
    if path == "/devices" and "page" not in request.url.params:
        return {
            "items": ST_DEVICES[:2],
            "_links": {"next": {"href": "https://api.smartthings.com/v1/devices?page=1"}},
        }
    if path == "/devices":
        return {"items": ST_DEVICES[2:], "_links": {"next": {"href": "https://evil.example/steal"}}}
    if path == "/locations":
        return {"items": [{"locationId": "loc-1", "name": "Zuhause"}]}
    if path == "/locations/loc-1/rooms":
        return {"items": [{"roomId": "room-dining", "name": "Essen"}, {"roomId": "room-bath", "name": "Bad"}]}
    if path == "/scenes":
        return {"items": [{"sceneId": "scene-1", "sceneName": "Gute Nacht", "sceneColor": "#1a2b3c"}]}
    if path.endswith("/status"):
        return ST_STATUS[path.split("/")[2]]
    if path.endswith("/health"):
        return {"state": "ONLINE"}
    if path.endswith("/commands") or path.endswith("/execute"):
        return {"results": [{"status": "ACCEPTED"}]}
    if path.startswith("/devices/"):
        return next(d for d in ST_DEVICES if d["deviceId"] == path.split("/")[2])
    return httpx.Response(404)


def test_smartthings_normalizes_and_follows_only_api_links() -> None:
    recorder = Recorder(st_handler)
    connector = smartthings.SmartThingsConnector(60, token="pat", transport=recorder.transport)
    run(connector.refresh())
    assert all(r.url.host == "api.smartthings.com" for r in recorder.requests)
    assert recorder.requests[0].headers["Authorization"] == "Bearer pat"
    light = connector.devices["smartthings:11111111-1111-1111-1111-111111111111"]
    assert (light.kind, light.room, light.state.on, light.state.brightness, light.state.color_temp) == (
        "light",
        "Essen",
        True,
        80,
        3000,
    )
    thermostat = connector.devices["smartthings:22222222-2222-2222-2222-222222222222"]
    assert thermostat.state.temperature == 20.0 and thermostat.state.heat_setpoint == 21.1  # °F -> °C
    assert thermostat.state.thermostat_modes == ["off", "heat", "auto"] and thermostat.state.hvac == "heating"
    lock = connector.devices["smartthings:33333333-3333-3333-3333-333333333333"]
    assert (lock.kind, lock.state.lock, lock.state.battery, lock.capabilities) == (
        "lock",
        "locked",
        44,
        ["lock", "unlock"],
    )
    assert connector.rooms["smartthings:room-bath"].device_ids == [thermostat.id]
    assert connector.scenes["smartthings:scene-1"].colors == ["#1a2b3c"]
    assert connector.account == "Zuhause"


def test_smartthings_commands_use_device_units() -> None:
    recorder = Recorder(st_handler)
    connector = smartthings.SmartThingsConnector(60, token="pat", transport=recorder.transport)
    run(connector.refresh())
    thermostat = connector.devices["smartthings:22222222-2222-2222-2222-222222222222"]
    light = connector.devices["smartthings:11111111-1111-1111-1111-111111111111"]
    run(connector.execute(thermostat, Command(type="heat_setpoint", value=22)))
    run(connector.execute(light, Command(type="brightness", value=33.6)))
    commands = [b for p, b in recorder.bodies("POST") if p.endswith("/commands")]
    assert commands[0]["commands"][0] == {
        "component": "main",
        "capability": "thermostatHeatingSetpoint",
        "command": "setHeatingSetpoint",
        "arguments": [72],
    }
    assert commands[1]["commands"][0]["arguments"] == [34]
    run(connector.activate_scene(connector.scenes["smartthings:scene-1"]))
    assert recorder.requests[-1].url.path == "/v1/scenes/scene-1/execute"


def test_smartthings_personal_token_expiry_is_reported() -> None:
    connector = smartthings.SmartThingsConnector(
        60, token="pat", transport=httpx.MockTransport(lambda r: httpx.Response(401))
    )
    with pytest.raises(VendorAuthError, match="24 h"):
        run(connector.refresh())


def test_oauth_refresh_rotates_and_persists_tokens() -> None:
    saved: list[TokenSet] = []
    token_calls: list[dict[str, str]] = []

    def handler(request: httpx.Request) -> Any:
        if request.url.path == "/oauth/token":
            token_calls.append(dict(httpx.QueryParams(request.content.decode())))
            assert request.headers["Authorization"].startswith("Basic ")
            n = len(token_calls)
            return {"access_token": f"access-{n}", "refresh_token": f"refresh-{n}", "expires_in": 86399}
        if request.headers["Authorization"] == "Bearer stale":
            return httpx.Response(401)
        return st_handler(request)

    async def save(tokens: TokenSet) -> None:
        saved.append(tokens)

    tokens = TokenSet("stale", "refresh-0", time.time() + 86000)
    connector = smartthings.SmartThingsConnector(
        60,
        oauth=smartthings.oauth_client("cid", "secret"),
        tokens=tokens,
        save_tokens=save,
        transport=Recorder(handler).transport,
    )
    run(connector.refresh())  # 401 with the stale token -> forced refresh -> retry
    assert token_calls[0]["grant_type"] == "refresh_token" and token_calls[0]["refresh_token"] == "refresh-0"
    assert [t.refresh_token for t in saved] == ["refresh-1"]
    assert connector.status().auth_mode == "oauth" and connector.token_expires_at() is not None


def test_token_keeper_refreshes_before_expiry() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> Any:
        calls.append(httpx.QueryParams(request.content.decode())["refresh_token"])
        return {"access_token": "new", "expires_in": 3599}  # Google: refresh token not rotated

    async def go() -> TokenKeeper:
        saved: list[TokenSet] = []

        async def save(t: TokenSet) -> None:
            saved.append(t)

        async with httpx.AsyncClient(transport=Recorder(handler).transport) as http:
            client = OAuthClient("google", "https://www.googleapis.com/oauth2/v4/token", "id", "secret", "body")
            keeper = TokenKeeper(client, TokenSet("old", "keep-me", time.time() + 3600), save, http)
            assert await keeper.access_token() == "old"  # fresh enough
            keeper.tokens.expires_at = time.time() + 300  # < 25 % of the lifetime left
            assert await keeper.access_token() == "new"
            assert saved[0].refresh_token == "keep-me"
            return keeper

    run(go())
    assert calls == ["keep-me"]


def test_rejected_refresh_token_requires_new_authorization() -> None:
    async def go() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(400))) as http:
            client = smartthings.oauth_client("id", "secret")
            with pytest.raises(VendorAuthError):
                await client.refresh(http, TokenSet("a", "b", 0))

    run(go())


# -----------------------------------------------------------------------------
# Google Nest (SDM)
# -----------------------------------------------------------------------------
def google_connector(handler: Handler) -> tuple[google.GoogleNestConnector, Recorder]:
    recorder = Recorder(handler)

    async def save(_t: TokenSet) -> None:
        return None

    connector = google.GoogleNestConnector(
        PROJECT,
        google.oauth_client("id", "secret"),
        TokenSet("access", "refresh", time.time() + 3600),
        save,
        60,
        transport=recorder.transport,
    )
    return connector, recorder


def google_ok(request: httpx.Request) -> Any:
    if request.method == "GET":
        return GOOGLE_DEVICES
    return {}


def test_google_normalizes_thermostat_and_doorbell() -> None:
    connector, recorder = google_connector(google_ok)
    run(connector.refresh())
    assert recorder.requests[0].url.path == f"/v1/enterprises/{PROJECT}/devices"
    thermostat = connector.devices["google:AVPHwEu1"]
    assert (thermostat.name, thermostat.room, thermostat.kind) == ("Wohnzimmer thermostat", "Wohnzimmer", "thermostat")
    state = thermostat.state
    assert (state.temperature, state.humidity, state.thermostat_mode, state.hvac) == (20.7, 41, "heatcool", "heating")
    assert (state.heat_setpoint, state.cool_setpoint) == (20.5, 24.5)
    assert state.thermostat_modes == ["heat", "cool", "heatcool", "off", "eco"]
    assert thermostat.capabilities == ["thermostat_mode", "heat_setpoint", "cool_setpoint"]
    doorbell = connector.devices["google:AVPHwEu2"]
    assert (doorbell.name, doorbell.kind, doorbell.online) == ("Klingel", "doorbell", False)
    assert connector.rooms["google:R1"].device_ids == ["google:AVPHwEu1"]


def test_google_commands() -> None:
    connector, recorder = google_connector(google_ok)
    run(connector.refresh())
    thermostat = connector.devices["google:AVPHwEu1"]
    run(connector.execute(thermostat, Command(type="heat_setpoint", value=21)))
    run(connector.execute(thermostat, Command(type="thermostat_mode", value="eco")))
    with pytest.raises(AppError) as err:
        run(connector.execute(thermostat, Command(type="heat_setpoint", value=19)))
    assert err.value.code == "ECO_ACTIVE"
    run(connector.execute(thermostat, Command(type="thermostat_mode", value="heat")))
    posts = recorder.bodies("POST")
    assert posts[0] == (
        f"/v1/enterprises/{PROJECT}/devices/AVPHwEu1:executeCommand",
        {
            "command": "sdm.devices.commands.ThermostatTemperatureSetpoint.SetRange",
            "params": {"heatCelsius": 21.0, "coolCelsius": 24.5},
        },
    )
    assert posts[1][1] == {"command": "sdm.devices.commands.ThermostatEco.SetMode", "params": {"mode": "MANUAL_ECO"}}
    assert [p[1]["command"].rsplit(".", 2)[-2] for p in posts[2:]] == ["ThermostatEco", "ThermostatMode"]
    assert posts[3][1]["params"] == {"mode": "HEAT"}


def test_google_error_messages_are_passed_on() -> None:
    connector, _ = google_connector(
        lambda r: (
            GOOGLE_DEVICES
            if r.method == "GET"
            else httpx.Response(400, json={"error": {"message": "Thermostat is in eco mode"}})
        )
    )
    run(connector.refresh())
    with pytest.raises(VendorError, match="eco mode"):
        run(connector.execute(connector.devices["google:AVPHwEu1"], Command(type="cool_setpoint", value=25)))


def test_authorize_urls() -> None:
    url = google.authorize_url(PROJECT, "client.apps.googleusercontent.com", "https://x.test/cb", "STATE")
    assert url.startswith(f"https://nestservices.google.com/partnerconnections/{PROJECT}/auth?")
    assert "access_type=offline" in url and "prompt=consent" in url and "sdm.service" in url and "state=STATE" in url
    url = smartthings.authorize_url("cid", "https://x.test/cb", "STATE")
    assert url.startswith("https://api.smartthings.com/oauth/authorize?") and "x%3Adevices%3A%2A" in url


# -----------------------------------------------------------------------------
# Hub, demo, OAuth state, redirect URIs
# -----------------------------------------------------------------------------
def test_hub_routes_commands_and_logs_activity() -> None:
    hub = SmartHomeHub([DemoConnector(60)])

    async def go() -> None:
        device = await hub.command("demo:floor", Command(type="brightness", value=55), "ctrl")
        assert device.state.on and device.state.brightness == 55
        await hub.room_command("demo:living", RoomCommand(type="off"), "ctrl")
        assert not hub.device("demo:ceiling").state.on
        await hub.activate_scene("demo:relax", "ctrl")
        assert hub.device("demo:strip").state.color == "#ff8a3d"
        with pytest.raises(AppError):
            await hub.command("demo:leak", Command(type="on"), "ctrl")
        with pytest.raises(AppError):
            await hub.command("hue:nope", Command(type="on"), "ctrl")

    run(go())
    state = hub.snapshot()
    assert state.activity[0].ok is False and state.activity[1].action == "scene"
    assert [r.name for r in state.rooms] == ["Eingang", "Küche", "Schlafzimmer", "Wohnzimmer"]


def test_oauth_state_is_single_use_and_bound_to_the_user() -> None:
    hub = SmartHomeHub()
    token = hub.create_state("google", "admin", "https://x.test/cb")
    with pytest.raises(AppError):
        hub.consume_state(token, "mallory")
    token = hub.create_state("google", "admin", "https://x.test/cb")
    assert hub.consume_state(token, "admin").vendor == "google"
    with pytest.raises(AppError):
        hub.consume_state(token, "admin")


def test_redirect_uri_rules() -> None:
    cb = "/api/v1/smarthome/oauth/callback"
    assert check_redirect_uri(f"http://localhost:5173{cb}", "http://localhost:5173", manual=False)
    bad = [
        (f"https://evil.test{cb}", "http://localhost:5173", False),
        ("http://localhost:5173/other", "http://localhost:5173", False),
        (f"http://localhost:5173{cb}?x=1", "http://localhost:5173", False),
        ("http://example.com/cb", None, True),
        ("https://user:pw@example.com/cb", None, True),
    ]
    for uri, origin, manual in bad:
        with pytest.raises(AppError):
            check_redirect_uri(uri, origin, manual)
    assert check_redirect_uri("https://www.google.com", None, manual=True)

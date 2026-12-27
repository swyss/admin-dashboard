"""Philips Hue: local bridge, CLIP API v2.

- Pairing: POST /api with `generateclientkey` while the link button is pressed.
- TLS: the bridge certificate is fetched once when pairing and pinned. Every
  later connection only trusts exactly this certificate (handshake fails
  before any request, and thus the application key, is sent).
- Updates: server-sent events from /eventstream/clip/v2 patch the cache;
  a full reload runs every `poll_seconds` as a safety net.
- Rate limits recommended by Hue: about 10 commands/s for lights, 1/s for groups.
"""

from __future__ import annotations

import asyncio
import copy
import ipaddress
import json
import logging
import math
import socket
import ssl
import time
from typing import Any

import httpx

from app.core.errors import AppError
from app.models.smarthome import (
    BridgeCandidate,
    Command,
    CommandType,
    DeviceKind,
    RoomCommand,
    SmartDevice,
    SmartDeviceState,
    SmartRoom,
    SmartScene,
)
from app.services.smarthome.base import Connector, VendorAuthError, VendorError, check_response, now
from app.services.smarthome.color import hex_to_xy, kelvin_to_mirek, mirek_to_kelvin, xy_to_hex

logger = logging.getLogger(__name__)

DISCOVERY_URL = "https://discovery.meethue.com/"
DEVICE_TYPE = "modular-admin#server"
LIGHT_INTERVAL = 0.1
GROUP_INTERVAL = 1.0


# -----------------------------------------------------------------------------
# Network helpers
# -----------------------------------------------------------------------------
def check_local_host(host: str) -> None:
    """The bridge must be in the local network (no requests to the internet with the app key)."""
    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise AppError(400, "HOST_UNKNOWN", f"Host {host} not found") from exc
    for info in infos:
        address = ipaddress.ip_address(info[4][0])
        if not (address.is_private or address.is_link_local or address.is_loopback):
            raise AppError(400, "HOST_NOT_LOCAL", "The Hue bridge must be in the local network")


def fetch_certificate(host: str, port: int = 443, timeout: float = 5.0) -> str:
    """PEM of the certificate the bridge presents (trust on first use while pairing)."""
    try:
        return ssl.get_server_certificate((host, port), timeout=timeout)
    except OSError as exc:
        raise AppError(502, "BRIDGE_UNREACHABLE", f"Hue bridge {host} not reachable: {exc}") from exc


def pinned_context(certificate_pem: str) -> ssl.SSLContext:
    """Trusts exactly the pinned certificate; the bridge id (CN) is not a hostname, so no name check."""
    context = ssl.create_default_context(cadata=certificate_pem)
    context.check_hostname = False
    context.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN  # leaf certificate as trust anchor
    context.verify_flags &= ~ssl.VERIFY_X509_STRICT  # bridge certificates are not RFC 5280 strict
    return context


async def discover(http: httpx.AsyncClient) -> list[BridgeCandidate]:
    """Bridges registered in the Hue discovery service for this public IP (rate limited by Signify)."""
    response = await http.get(DISCOVERY_URL, timeout=10)
    if response.status_code == 429:
        raise VendorError("hue", "discovery rate limited, enter the IP address manually", status_code=429)
    body = check_response("hue", response) or []
    return [
        BridgeCandidate(id=str(b.get("id", "")), host=str(b["internalipaddress"]))
        for b in body
        if isinstance(b, dict) and b.get("internalipaddress")
    ]


async def pair(http: httpx.AsyncClient) -> dict[str, str]:
    """Registers the application (link button must have been pressed within the last 30 s)."""
    response = await http.post("/api", json={"devicetype": DEVICE_TYPE, "generateclientkey": True})
    body = check_response("hue", response)
    entry = body[0] if isinstance(body, list) and body else {}
    if "success" in entry:
        return {"app_key": entry["success"]["username"], "client_key": entry["success"].get("clientkey", "")}
    error = entry.get("error", {})
    if error.get("type") == 101:
        raise AppError(409, "LINK_BUTTON", "Press the link button on the bridge, then try again within 30 s")
    raise VendorError("hue", str(error.get("description", "pairing failed")))


async def bridge_config(http: httpx.AsyncClient) -> dict[str, Any]:
    """Public bridge configuration (id, name, versions), no key required."""
    body = check_response("hue", await http.get("/api/0/config"))
    return body if isinstance(body, dict) else {}


# -----------------------------------------------------------------------------
# Normalization
# -----------------------------------------------------------------------------
def _get(data: dict[str, Any], *path: str) -> Any:
    for key in path:
        if not isinstance(data, dict):
            return None
        data = data.get(key)  # type: ignore[assignment]
    return data


def _report(resource: dict[str, Any], name: str, field: str) -> Any:
    """Newer firmware reports sensor values in `<name>_report`; older directly in `<name>`."""
    value = _get(resource, name, f"{name}_report", field)
    return value if value is not None else _get(resource, name, field)


class HueModel:
    """Normalizes the flat CLIP v2 resource list (devices own services: light, motion, ...)."""

    def __init__(self, resources: dict[str, dict[str, Any]]) -> None:
        self.resources = resources
        self.light_of: dict[str, str] = {}  # device id -> light service id
        self.group_of: dict[str, str] = {}  # room id -> grouped_light id

    def by_type(self, rtype: str) -> list[dict[str, Any]]:
        return [r for r in self.resources.values() if r.get("type") == rtype]

    def services(self, device: dict[str, Any], rtype: str) -> list[dict[str, Any]]:
        return [
            self.resources[s["rid"]]
            for s in device.get("services", [])
            if s.get("rtype") == rtype and s.get("rid") in self.resources
        ]

    def build(self) -> tuple[dict[str, SmartDevice], dict[str, SmartRoom], dict[str, SmartScene]]:
        room_of: dict[str, tuple[str, str]] = {}
        rooms: dict[str, SmartRoom] = {}
        for kind in ("room", "zone"):
            for group in self.by_type(kind):
                room_id = f"hue:{group['id']}"
                members: list[str] = []
                for child in group.get("children", []):
                    if child.get("rtype") == "device":
                        members.append(child["rid"])
                    elif child.get("rtype") == "light" and child.get("rid") in self.resources:
                        owner = _get(self.resources[child["rid"]], "owner", "rid")
                        if owner:
                            members.append(owner)
                name = str(_get(group, "metadata", "name") or kind)
                if kind == "room":
                    for device_id in members:
                        room_of[device_id] = (room_id, name)
                grouped = next((s["rid"] for s in group.get("services", []) if s.get("rtype") == "grouped_light"), None)
                if grouped:
                    self.group_of[room_id] = grouped
                rooms[room_id] = SmartRoom(
                    id=room_id,
                    vendor="hue",
                    name=name,
                    device_ids=[f"hue:{d}" for d in dict.fromkeys(members)],
                    grouped=grouped is not None,
                )

        devices: dict[str, SmartDevice] = {}
        for device in self.by_type("device"):
            if self.services(device, "bridge"):
                continue  # the bridge itself
            normalized = self._device(device, room_of.get(device["id"]))
            if normalized is not None:
                devices[normalized.id] = normalized

        scenes: dict[str, SmartScene] = {}
        for scene in self.by_type("scene"):
            group_id = _get(scene, "group", "rid")
            room = rooms.get(f"hue:{group_id}") if group_id else None
            colors: list[str] = []
            for action in scene.get("actions", []):
                xy = _get(action, "action", "color", "xy")
                mirek = _get(action, "action", "color_temperature", "mirek")
                if xy:
                    colors.append(xy_to_hex(xy["x"], xy["y"]))
                elif mirek:
                    colors.append(_kelvin_hex(mirek_to_kelvin(mirek)))
            scenes[f"hue:{scene['id']}"] = SmartScene(
                id=f"hue:{scene['id']}",
                vendor="hue",
                name=str(_get(scene, "metadata", "name") or "Scene"),
                room=room.name if room else None,
                colors=list(dict.fromkeys(colors))[:5],
            )
        return devices, rooms, scenes

    def _device(self, device: dict[str, Any], room: tuple[str, str] | None) -> SmartDevice | None:
        lights = self.services(device, "light")
        state = SmartDeviceState()
        capabilities: list[CommandType] = []
        kind: DeviceKind = "other"
        archetype = _get(device, "product_data", "product_archetype")

        if lights:
            light = lights[0]
            self.light_of[device["id"]] = light["id"]
            state.on = bool(_get(light, "on", "on"))
            capabilities += ["on", "off"]
            kind = "plug" if archetype == "plug" else "light"
            if light.get("dimming"):
                state.brightness = round(float(_get(light, "dimming", "brightness") or 0), 1)
                capabilities.append("brightness")
                kind = "light"
            if light.get("color_temperature"):
                capabilities.append("color_temp")
                schema = _get(light, "color_temperature", "mirek_schema") or {}
                if schema.get("mirek_maximum"):
                    state.color_temp_min = mirek_to_kelvin(schema["mirek_maximum"])
                if schema.get("mirek_minimum"):
                    state.color_temp_max = mirek_to_kelvin(schema["mirek_minimum"])
                mirek = _get(light, "color_temperature", "mirek")
                if mirek and _get(light, "color_temperature", "mirek_valid") is not False:
                    state.color_temp = mirek_to_kelvin(mirek)
            if light.get("color"):
                capabilities.append("color")
                xy = _get(light, "color", "xy")
                if xy and state.color_temp is None:
                    state.color = xy_to_hex(xy["x"], xy["y"])

        for motion in self.services(device, "motion"):
            state.motion = bool(_report(motion, "motion", "motion"))
            kind = "sensor" if kind == "other" else kind
        for temperature in self.services(device, "temperature"):
            value = _report(temperature, "temperature", "temperature")
            state.temperature = round(float(value), 1) if value is not None else None
            kind = "sensor" if kind == "other" else kind
        for level in self.services(device, "light_level"):
            raw = _report(level, "light_level", "light_level")
            state.illuminance = round(10 ** ((float(raw) - 1) / 10000), 1) if raw else None
        for contact in self.services(device, "contact"):
            raw = _report(contact, "contact", "state")
            state.contact = "closed" if raw == "contact" else "open" if raw == "no_contact" else None
            kind = "sensor" if kind == "other" else kind
        for power in self.services(device, "device_power"):
            battery = _get(power, "power_state", "battery_level")
            state.battery = float(battery) if battery is not None else None

        if kind == "other" and not capabilities:
            return None  # buttons, bridges, etc. are not shown
        connectivity = self.services(device, "zigbee_connectivity")
        online = not connectivity or _get(connectivity[0], "status") == "connected"
        return SmartDevice(
            id=f"hue:{device['id']}",
            vendor="hue",
            name=str(_get(device, "metadata", "name") or "Hue"),
            room=room[1] if room else None,
            room_id=room[0] if room else None,
            kind=kind,
            model=_get(device, "product_data", "product_name"),
            online=online,
            capabilities=capabilities,
            state=state,
            updated_at=now(),
        )


def _kelvin_hex(kelvin: int) -> str:
    """Approximate colour of a white light for scene previews (Tanner Helland approximation)."""
    t = max(1000, min(40000, kelvin)) / 100
    r = 255 if t <= 66 else 329.698727446 * (t - 60) ** -0.1332047592
    g = 99.4708025861 * math.log(t) - 161.1195681661 if t <= 66 else 288.1221695283 * (t - 60) ** -0.0755148492
    b = 255 if t >= 66 else 0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307
    return "#" + "".join(f"{round(max(0, min(255, c))):02x}" for c in (r, g, b))


def merge(target: dict[str, Any], patch: dict[str, Any]) -> None:
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            merge(target[key], value)
        else:
            target[key] = copy.deepcopy(value)


# -----------------------------------------------------------------------------
# Connector
# -----------------------------------------------------------------------------
class HueConnector(Connector):
    vendor = "hue"
    auth_mode = "local"

    def __init__(
        self,
        host: str,
        app_key: str,
        certificate: str,
        bridge_id: str | None,
        poll_seconds: int,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        super().__init__(poll_seconds)
        self.account = bridge_id or host
        verify: ssl.SSLContext | bool = pinned_context(certificate) if transport is None else False
        self._http = httpx.AsyncClient(
            base_url=f"https://{host}",
            headers={"hue-application-key": app_key},
            verify=verify,
            timeout=httpx.Timeout(10.0, read=10.0),
            transport=transport,
        )
        self._resources: dict[str, dict[str, Any]] = {}
        self._model = HueModel({})
        self._last_light = 0.0
        self._last_group = 0.0
        self._throttle = asyncio.Lock()

    async def close(self) -> None:
        await self._http.aclose()

    # -- Reading ------------------------------------------------------------------------
    async def refresh(self) -> None:
        body = check_response("hue", await self._http.get("/clip/v2/resource"))
        errors = (body or {}).get("errors") or []
        if errors:
            raise VendorError("hue", "; ".join(str(e.get("description")) for e in errors))
        self._resources = {r["id"]: r for r in (body or {}).get("data", []) if isinstance(r, dict) and "id" in r}
        self._rebuild()

    def _rebuild(self) -> None:
        self._model = HueModel(self._resources)
        self.devices, self.rooms, self.scenes = self._model.build()

    def apply_events(self, events: list[dict[str, Any]]) -> None:
        """Patches the cache with event stream data (`update`, `add`, `delete`)."""
        changed = False
        for event in events:
            for item in event.get("data", []):
                rid = item.get("id")
                if not rid:
                    continue
                if event.get("type") == "delete":
                    changed |= self._resources.pop(rid, None) is not None
                elif event.get("type") == "add" or rid not in self._resources:
                    self._resources[rid] = copy.deepcopy(item)
                    changed = True
                else:
                    merge(self._resources[rid], item)
                    changed = True
        if changed:
            self._rebuild()

    async def run(self) -> None:
        await asyncio.gather(super().run(), self._event_loop())

    async def _event_loop(self) -> None:
        backoff = 1.0
        while True:
            try:
                async with self._http.stream(
                    "GET",
                    "/eventstream/clip/v2",
                    headers={"Accept": "text/event-stream"},
                    timeout=httpx.Timeout(10.0, read=None),
                ) as response:
                    if response.status_code >= 400:
                        await response.aread()
                        check_response("hue", response)
                    backoff = 1.0
                    async for line in response.aiter_lines():
                        if line.startswith("data:"):
                            try:
                                self.apply_events(json.loads(line[5:]))
                            except (ValueError, TypeError):
                                logger.debug("Ignoring malformed Hue event")
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # reconnect; the poll loop reports persistent errors
                logger.debug("Hue event stream interrupted: %s", exc)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60.0)

    # -- Commands -------------------------------------------------------------------------
    async def _put(self, rtype: str, rid: str, body: dict[str, Any]) -> None:
        interval = GROUP_INTERVAL if rtype == "grouped_light" else LIGHT_INTERVAL
        async with self._throttle:
            last = self._last_group if rtype == "grouped_light" else self._last_light
            wait = interval - (time.monotonic() - last)
            if wait > 0:
                await asyncio.sleep(wait)
            response = await self._http.put(f"/clip/v2/resource/{rtype}/{rid}", json=body)
            if rtype == "grouped_light":
                self._last_group = time.monotonic()
            else:
                self._last_light = time.monotonic()
        result = check_response("hue", response) or {}
        errors = result.get("errors") or []
        if errors:
            raise VendorError("hue", "; ".join(str(e.get("description")) for e in errors), status_code=400)

    async def execute(self, device: SmartDevice, command: Command) -> None:
        if command.type not in device.capabilities:
            raise AppError(400, "NOT_SUPPORTED", f"{device.name} does not support {command.type}")
        rid = self._model.light_of.get(device.id.removeprefix("hue:"))
        if rid is None:
            raise AppError(400, "NOT_SUPPORTED", f"{device.name} cannot be controlled")
        body: dict[str, Any]
        value = command.value
        if command.type in ("on", "off"):
            body = {"on": {"on": command.type == "on"}}
        elif command.type == "brightness":
            assert isinstance(value, int | float)
            body = {"on": {"on": value > 0}} if value == 0 else {"on": {"on": True}, "dimming": {"brightness": value}}
        elif command.type == "color_temp":
            assert isinstance(value, int | float)
            schema = _get(self._resources.get(rid, {}), "color_temperature", "mirek_schema") or {}
            mirek = kelvin_to_mirek(value)
            mirek = max(schema.get("mirek_minimum", 153), min(schema.get("mirek_maximum", 500), mirek))
            body = {"on": {"on": True}, "color_temperature": {"mirek": mirek}}
        elif command.type == "color":
            assert isinstance(value, str)
            x, y = hex_to_xy(value)
            body = {"on": {"on": True}, "color": {"xy": {"x": x, "y": y}}}
        else:
            raise AppError(400, "NOT_SUPPORTED", f"{device.name} does not support {command.type}")
        await self._put("light", rid, body)
        # Optimistic: the event stream confirms shortly after
        if rid in self._resources:
            merge(self._resources[rid], body)
            if command.type == "color":
                self._resources[rid].setdefault("color_temperature", {})["mirek_valid"] = False
            elif command.type == "color_temp":
                self._resources[rid]["color_temperature"]["mirek_valid"] = True
            self._rebuild()

    async def room_command(self, room: SmartRoom, command: RoomCommand) -> None:
        grouped = self._model.group_of.get(room.id)
        if grouped is None:
            await super().room_command(room, command)
            return
        if command.type == "brightness":
            assert command.value is not None
            body: dict[str, Any] = {"on": {"on": command.value > 0}}
            if command.value > 0:
                body["dimming"] = {"brightness": command.value}
        else:
            body = {"on": {"on": command.type == "on"}}
        await self._put("grouped_light", grouped, body)

    async def activate_scene(self, scene: SmartScene) -> None:
        await self._put("scene", scene.id.removeprefix("hue:"), {"recall": {"action": "active"}})


# -----------------------------------------------------------------------------
# Pairing flow
# -----------------------------------------------------------------------------
async def pair_bridge(host: str, transport: httpx.AsyncBaseTransport | None = None) -> dict[str, Any]:
    """Pins the certificate, reads the bridge id and registers an application key."""
    if transport is None:
        await asyncio.to_thread(check_local_host, host)
        certificate = await asyncio.to_thread(fetch_certificate, host)
        verify: ssl.SSLContext | bool = pinned_context(certificate)
    else:
        certificate, verify = "", False
    async with httpx.AsyncClient(base_url=f"https://{host}", verify=verify, timeout=10, transport=transport) as http:
        try:
            config = await bridge_config(http)
            keys = await pair(http)
        except httpx.HTTPError as exc:
            raise AppError(502, "BRIDGE_UNREACHABLE", f"Hue bridge {host} not reachable: {exc}") from exc
    if not keys.get("app_key"):
        raise VendorAuthError("hue", "no application key returned")
    return {
        "host": host,
        "bridge_id": str(config.get("bridgeid", "")).lower() or None,
        "name": config.get("name"),
        "certificate": certificate,
        **keys,
    }

"""Samsung SmartThings: cloud REST API (https://api.smartthings.com/v1).

Authentication:
- token: personal access token (new tokens are valid for 24 h only; older
  long-lived tokens keep working until SmartThings retires them),
- oauth: API-only app (authorization code flow). Access tokens last ~24 h,
  refresh tokens rotate on every refresh and are persisted at once.

The API has no push for API-only apps: devices are polled (statuses with
limited concurrency) and the device is re-read after each command.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode

import httpx

from app.core.errors import AppError
from app.models.smarthome import (
    Command,
    CommandType,
    DeviceKind,
    SmartDevice,
    SmartDeviceState,
    SmartRoom,
    SmartScene,
    ThermostatMode,
)
from app.services.smarthome.base import (
    Connector,
    OAuthClient,
    SaveTokens,
    TokenKeeper,
    TokenSet,
    VendorAuthError,
    VendorError,
    check_response,
    now,
)
from app.services.smarthome.color import hex_to_hs, hs_to_hex

logger = logging.getLogger(__name__)

API_URL = "https://api.smartthings.com/v1"
AUTHORIZE_URL = "https://api.smartthings.com/oauth/authorize"
TOKEN_URL = "https://api.smartthings.com/oauth/token"  # noqa: S105  (endpoint, not a secret)
SCOPES = "r:devices:* x:devices:* r:locations:* r:scenes:* x:scenes:*"
STATUS_CONCURRENCY = 4
MAX_PAGES = 20

CATEGORY_KIND: dict[str, DeviceKind] = {
    "Light": "light",
    "Switch": "switch",
    "SmartPlug": "plug",
    "Thermostat": "thermostat",
    "AirConditioner": "thermostat",
    "SmartLock": "lock",
    "Blind": "shade",
    "WindowShade": "shade",
    "Camera": "camera",
    "Doorbell": "doorbell",
    "MotionSensor": "sensor",
    "ContactSensor": "sensor",
    "MultiFunctionalSensor": "sensor",
    "TempSensor": "sensor",
    "LeakSensor": "sensor",
    "PresenceSensor": "sensor",
    "Television": "display",
}
CAPABILITY_COMMANDS: dict[str, tuple[CommandType, ...]] = {
    "switch": ("on", "off"),
    "switchLevel": ("brightness",),
    "colorTemperature": ("color_temp",),
    "colorControl": ("color",),
    "thermostatMode": ("thermostat_mode",),
    "thermostatHeatingSetpoint": ("heat_setpoint",),
    "thermostatCoolingSetpoint": ("cool_setpoint",),
    "lock": ("lock", "unlock"),
    "windowShadeLevel": ("shade_level",),
}
MODE_FROM_ST: dict[str, ThermostatMode] = {
    "off": "off",
    "heat": "heat",
    "cool": "cool",
    "auto": "auto",
    "eco": "eco",
    "emergency heat": "heat",
}
MODE_TO_ST = {"off": "off", "heat": "heat", "cool": "cool", "auto": "auto", "heatcool": "auto", "eco": "eco"}


def authorize_url(client_id: str, redirect_uri: str, state: str) -> str:
    query = {
        "client_id": client_id,
        "response_type": "code",
        "redirect_uri": redirect_uri,
        "scope": SCOPES,
        "state": state,
    }
    return f"{AUTHORIZE_URL}?{urlencode(query)}"


def oauth_client(client_id: str, client_secret: str) -> OAuthClient:
    return OAuthClient("smartthings", TOKEN_URL, client_id, client_secret, auth_style="basic")


def _value(status: dict[str, Any], capability: str, attribute: str) -> tuple[Any, str | None]:
    entry = status.get(capability, {}).get(attribute, {})
    return (entry.get("value"), entry.get("unit")) if isinstance(entry, dict) else (None, None)


def _celsius(value: Any, unit: str | None) -> float | None:
    if value is None:
        return None
    number = float(value)
    return round((number - 32) * 5 / 9, 1) if unit == "F" else round(number, 1)


def normalize_device(
    device: dict[str, Any], status: dict[str, Any] | None, rooms: dict[str, str]
) -> tuple[SmartDevice, str | None]:
    """Returns the device and the temperature unit of its thermostat (for setpoint commands)."""
    components = device.get("components") or [{}]
    main = next((c for c in components if c.get("id") == "main"), components[0])
    capability_ids = {c.get("id") for c in main.get("capabilities", [])}
    categories = [c.get("name") for c in main.get("categories", [])]
    main_status = ((status or {}).get("components") or {}).get("main", {})

    commands: list[CommandType] = []
    for capability, provided in CAPABILITY_COMMANDS.items():
        if capability in capability_ids:
            commands += provided

    state = SmartDeviceState()
    unit: str | None = None
    switch, _ = _value(main_status, "switch", "switch")
    if switch is not None:
        state.on = switch == "on"
    level, _ = _value(main_status, "switchLevel", "level")
    state.brightness = float(level) if level is not None else None
    kelvin, _ = _value(main_status, "colorTemperature", "colorTemperature")
    state.color_temp = int(kelvin) if kelvin else None
    hue, _ = _value(main_status, "colorControl", "hue")
    saturation, _ = _value(main_status, "colorControl", "saturation")
    if hue is not None and saturation is not None and float(saturation) > 0:
        state.color = hs_to_hex(float(hue), float(saturation))
    if "colorTemperature" in capability_ids:
        state.color_temp_min, state.color_temp_max = 2000, 6500
    temperature, temp_unit = _value(main_status, "temperatureMeasurement", "temperature")
    state.temperature = _celsius(temperature, temp_unit)
    humidity, _ = _value(main_status, "relativeHumidityMeasurement", "humidity")
    state.humidity = float(humidity) if humidity is not None else None
    lux, _ = _value(main_status, "illuminanceMeasurement", "illuminance")
    state.illuminance = float(lux) if lux is not None else None
    motion, _ = _value(main_status, "motionSensor", "motion")
    state.motion = motion == "active" if motion is not None else None
    contact, _ = _value(main_status, "contactSensor", "contact")
    state.contact = contact if contact in ("open", "closed") else None
    battery, _ = _value(main_status, "battery", "battery")
    state.battery = float(battery) if battery is not None else None
    power, _ = _value(main_status, "powerMeter", "power")
    state.power = float(power) if power is not None else None
    energy, _ = _value(main_status, "energyMeter", "energy")
    state.energy = float(energy) if energy is not None else None
    mode, _ = _value(main_status, "thermostatMode", "thermostatMode")
    state.thermostat_mode = MODE_FROM_ST.get(str(mode)) if mode is not None else None
    supported, _ = _value(main_status, "thermostatMode", "supportedThermostatModes")
    if isinstance(supported, list):
        state.thermostat_modes = list(dict.fromkeys(MODE_FROM_ST[m] for m in supported if m in MODE_FROM_ST))
    heat, unit_heat = _value(main_status, "thermostatHeatingSetpoint", "heatingSetpoint")
    cool, unit_cool = _value(main_status, "thermostatCoolingSetpoint", "coolingSetpoint")
    state.heat_setpoint = _celsius(heat, unit_heat)
    state.cool_setpoint = _celsius(cool, unit_cool)
    unit = unit_heat or unit_cool or temp_unit
    operating, _ = _value(main_status, "thermostatOperatingState", "thermostatOperatingState")
    if operating is not None:
        state.hvac = {"heating": "heating", "cooling": "cooling", "idle": "idle", "off": "off"}.get(
            str(operating), "idle"
        )  # type: ignore[assignment]
    lock, _ = _value(main_status, "lock", "lock")
    if lock is not None:
        state.lock = lock if lock in ("locked", "unlocked", "jammed") else "unknown"
    shade, _ = _value(main_status, "windowShadeLevel", "shadeLevel")
    state.shade_level = float(shade) if shade is not None else None

    kind: DeviceKind = next((CATEGORY_KIND[c] for c in categories if c in CATEGORY_KIND), "other")
    if kind == "other":
        if "thermostatMode" in capability_ids:
            kind = "thermostat"
        elif "lock" in capability_ids:
            kind = "lock"
        elif "windowShadeLevel" in capability_ids or "windowShade" in capability_ids:
            kind = "shade"
        elif "switchLevel" in capability_ids or "colorControl" in capability_ids:
            kind = "light"
        elif "switch" in capability_ids:
            kind = "switch"
        elif capability_ids & {"motionSensor", "contactSensor", "temperatureMeasurement", "waterSensor"}:
            kind = "sensor"

    health = str(((status or {}).get("healthState") or {}).get("state", "ONLINE") or "ONLINE")
    room_id = device.get("roomId")
    return (
        SmartDevice(
            id=f"smartthings:{device['deviceId']}",
            vendor="smartthings",
            name=str(device.get("label") or device.get("name") or "SmartThings"),
            room=rooms.get(room_id) if room_id else None,
            room_id=f"smartthings:{room_id}" if room_id else None,
            kind=kind,
            model=device.get("deviceTypeName") or device.get("manufacturerName"),
            online=status is not None and health.upper() != "OFFLINE",
            capabilities=commands,
            state=state,
            updated_at=now(),
        ),
        unit,
    )


class SmartThingsConnector(Connector):
    vendor = "smartthings"

    def __init__(
        self,
        poll_seconds: int,
        token: str | None = None,
        oauth: OAuthClient | None = None,
        tokens: TokenSet | None = None,
        save_tokens: SaveTokens | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        super().__init__(poll_seconds)
        self._http = httpx.AsyncClient(base_url=API_URL, timeout=15, transport=transport)
        self._token = token
        self._keeper: TokenKeeper | None = None
        if oauth is not None and tokens is not None and save_tokens is not None:
            self._keeper = TokenKeeper(oauth, tokens, save_tokens, self._http)
            self.auth_mode = "oauth"
        elif token:
            self.auth_mode = "token"
        else:
            raise ValueError("SmartThings needs a token or OAuth tokens")
        self._units: dict[str, str | None] = {}

    async def close(self) -> None:
        await self._http.aclose()

    def token_expires_at(self) -> datetime | None:
        if self._keeper is None:
            return None
        return datetime.fromtimestamp(self._keeper.tokens.expires_at, UTC)

    async def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        for attempt in (0, 1):
            token = await self._keeper.access_token(force=attempt == 1) if self._keeper else self._token
            response = await self._http.request(
                method, path, headers={"Authorization": f"Bearer {token}", "Accept": "application/json"}, **kwargs
            )
            if response.status_code == 401 and self._keeper is not None and attempt == 0:
                continue  # access token revoked early: refresh once
            if response.status_code == 401 and self._keeper is None:
                raise VendorAuthError("smartthings", "token invalid or expired (personal tokens last 24 h)")
            return check_response("smartthings", response)
        raise VendorAuthError("smartthings")

    async def _paged(self, path: str) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        url: str | None = path
        for _ in range(MAX_PAGES):
            if url is None:
                break
            body = await self._request("GET", url) or {}
            items += [i for i in body.get("items", []) if isinstance(i, dict)]
            href = ((body.get("_links") or {}).get("next") or {}).get("href")
            # Only follow links to the API itself
            url = href.removeprefix(API_URL) if isinstance(href, str) and href.startswith(API_URL) else None
        return items

    async def refresh(self) -> None:
        devices = await self._paged("/devices")
        locations = await self._paged("/locations")
        self.account = ", ".join(str(loc.get("name")) for loc in locations if loc.get("name")) or None
        rooms: dict[str, str] = {}
        for location in locations:
            for room in await self._paged(f"/locations/{location['locationId']}/rooms"):
                rooms[room["roomId"]] = str(room.get("name") or "Room")
        try:
            scenes = await self._paged("/scenes")
        except VendorAuthError:
            scenes = []  # token without scene scope

        semaphore = asyncio.Semaphore(STATUS_CONCURRENCY)

        async def status_of(device: dict[str, Any]) -> dict[str, Any] | None:
            async with semaphore:
                try:
                    status = await self._request("GET", f"/devices/{device['deviceId']}/status")
                    health = await self._request("GET", f"/devices/{device['deviceId']}/health")
                    return {**(status or {}), "healthState": health}
                except VendorAuthError:
                    raise
                except VendorError as exc:
                    logger.debug("SmartThings status of %s failed: %s", device.get("deviceId"), exc.message)
                    return None

        statuses = await asyncio.gather(*(status_of(d) for d in devices))
        normalized: dict[str, SmartDevice] = {}
        for device, status in zip(devices, statuses, strict=True):
            item, unit = normalize_device(device, status, rooms)
            normalized[item.id] = item
            self._units[item.id] = unit
        self.devices = normalized
        self.rooms = {
            f"smartthings:{room_id}": SmartRoom(
                id=f"smartthings:{room_id}",
                vendor="smartthings",
                name=name,
                device_ids=[d.id for d in normalized.values() if d.room_id == f"smartthings:{room_id}"],
            )
            for room_id, name in rooms.items()
        }
        self.scenes = {
            f"smartthings:{s['sceneId']}": SmartScene(
                id=f"smartthings:{s['sceneId']}",
                vendor="smartthings",
                name=str(s.get("sceneName") or "Scene"),
                colors=[s["sceneColor"]] if str(s.get("sceneColor", "")).startswith("#") else [],
            )
            for s in scenes
            if s.get("sceneId")
        }

    def _setpoint(self, device: SmartDevice, celsius: float) -> float:
        unit = self._units.get(device.id)
        return round(celsius * 9 / 5 + 32) if unit == "F" else celsius

    async def execute(self, device: SmartDevice, command: Command) -> None:
        if command.type not in device.capabilities:
            raise AppError(400, "NOT_SUPPORTED", f"{device.name} does not support {command.type}")
        value = command.value
        capability, name, arguments = {
            "on": ("switch", "on", []),
            "off": ("switch", "off", []),
            "brightness": ("switchLevel", "setLevel", [round(float(value or 0))]),
            "color_temp": ("colorTemperature", "setColorTemperature", [round(float(value or 0))]),
            "thermostat_mode": ("thermostatMode", "setThermostatMode", [MODE_TO_ST.get(str(value), "auto")]),
            "heat_setpoint": (
                "thermostatHeatingSetpoint",
                "setHeatingSetpoint",
                [self._setpoint(device, float(value or 0))],
            ),
            "cool_setpoint": (
                "thermostatCoolingSetpoint",
                "setCoolingSetpoint",
                [self._setpoint(device, float(value or 0))],
            ),
            "lock": ("lock", "lock", []),
            "unlock": ("lock", "unlock", []),
            "shade_level": ("windowShadeLevel", "setShadeLevel", [round(float(value or 0))]),
        }.get(command.type, ("colorControl", "setColor", []))
        if command.type == "color":
            hue, saturation = hex_to_hs(str(value))
            arguments = [{"hue": hue, "saturation": saturation}]
        body = {"commands": [{"component": "main", "capability": capability, "command": name, "arguments": arguments}]}
        await self._request("POST", f"/devices/{device.id.removeprefix('smartthings:')}/commands", json=body)
        await self._reload(device)

    async def _reload(self, device: SmartDevice) -> None:
        """Re-reads one device; failures keep the previous state (next poll corrects it)."""
        raw_id = device.id.removeprefix("smartthings:")
        try:
            raw = await self._request("GET", f"/devices/{raw_id}")
            status = await self._request("GET", f"/devices/{raw_id}/status")
        except VendorError:
            return
        rooms = {r.id.removeprefix("smartthings:"): r.name for r in self.rooms.values()}
        item, unit = normalize_device(raw, status, rooms)
        self.devices[item.id] = item
        self._units[item.id] = unit

    async def activate_scene(self, scene: SmartScene) -> None:
        await self._request("POST", f"/scenes/{scene.id.removeprefix('smartthings:')}/execute")

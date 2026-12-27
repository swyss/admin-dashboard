"""Google Nest via the Smart Device Management (SDM) API.

Only Nest thermostats, cameras, doorbells and the Hub Max are available;
other devices in the Google Home app have no server-side API. Requires a
Device Access project (one-time registration fee) and OAuth 2.0 with the
`sdm.service` scope. Access tokens last one hour; the refresh token stays.
Device lists already contain the trait values, so one call per poll is enough.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from urllib.parse import quote, urlencode

import httpx

from app.core.errors import AppError
from app.models.smarthome import (
    Command,
    CommandType,
    DeviceKind,
    SmartDevice,
    SmartDeviceState,
    SmartRoom,
    ThermostatMode,
)
from app.services.smarthome.base import (
    Connector,
    OAuthClient,
    SaveTokens,
    TokenKeeper,
    TokenSet,
    VendorError,
    check_response,
    now,
)

API_URL = "https://smartdevicemanagement.googleapis.com/v1"
TOKEN_URL = "https://www.googleapis.com/oauth2/v4/token"  # noqa: S105  (endpoint, not a secret)
SCOPE = "https://www.googleapis.com/auth/sdm.service"
T = "sdm.devices.traits."
C = "sdm.devices.commands."

TYPE_KIND: dict[str, DeviceKind] = {
    "THERMOSTAT": "thermostat",
    "CAMERA": "camera",
    "DOORBELL": "doorbell",
    "DISPLAY": "display",
}


def authorize_url(project_id: str, client_id: str, redirect_uri: str, state: str) -> str:
    query = {
        "redirect_uri": redirect_uri,
        "access_type": "offline",
        "prompt": "consent",
        "client_id": client_id,
        "response_type": "code",
        "scope": SCOPE,
        "state": state,
    }
    return f"https://nestservices.google.com/partnerconnections/{quote(project_id)}/auth?{urlencode(query)}"


def oauth_client(client_id: str, client_secret: str) -> OAuthClient:
    return OAuthClient("google", TOKEN_URL, client_id, client_secret, auth_style="body")


def normalize_device(device: dict[str, Any]) -> SmartDevice:
    traits = device.get("traits") or {}
    kind = TYPE_KIND.get(str(device.get("type", "")).rsplit(".", 1)[-1], "other")
    parent: dict[str, Any] = next(iter(device.get("parentRelations") or []), {})
    room_name = parent.get("displayName")
    raw_id = str(device.get("name", "")).rsplit("/", 1)[-1]

    state = SmartDeviceState()
    commands: list[CommandType] = []
    if f"{T}Temperature" in traits:
        value = traits[f"{T}Temperature"].get("ambientTemperatureCelsius")
        state.temperature = round(float(value), 1) if value is not None else None
    if f"{T}Humidity" in traits:
        value = traits[f"{T}Humidity"].get("ambientHumidityPercent")
        state.humidity = float(value) if value is not None else None
    if f"{T}ThermostatMode" in traits:
        mode_trait = traits[f"{T}ThermostatMode"]
        modes: list[ThermostatMode] = [m.lower() for m in mode_trait.get("availableModes", [])]
        state.thermostat_mode = str(mode_trait.get("mode", "OFF")).lower()  # type: ignore[assignment]
        if f"{T}ThermostatEco" in traits:
            modes.append("eco")
        state.thermostat_modes = modes
        commands.append("thermostat_mode")
    eco = traits.get(f"{T}ThermostatEco") or {}
    if eco.get("mode") == "MANUAL_ECO":
        state.thermostat_mode = "eco"
        state.heat_setpoint = eco.get("heatCelsius")
        state.cool_setpoint = eco.get("coolCelsius")
    elif f"{T}ThermostatTemperatureSetpoint" in traits:
        setpoint = traits[f"{T}ThermostatTemperatureSetpoint"]
        state.heat_setpoint = setpoint.get("heatCelsius")
        state.cool_setpoint = setpoint.get("coolCelsius")
    if state.heat_setpoint is not None:
        state.heat_setpoint = round(float(state.heat_setpoint), 1)
        commands.append("heat_setpoint")
    if state.cool_setpoint is not None:
        state.cool_setpoint = round(float(state.cool_setpoint), 1)
        commands.append("cool_setpoint")
    if state.thermostat_mode in ("heat", "heatcool") and "heat_setpoint" not in commands:
        commands.append("heat_setpoint")
    if state.thermostat_mode in ("cool", "heatcool") and "cool_setpoint" not in commands:
        commands.append("cool_setpoint")
    hvac = (traits.get(f"{T}ThermostatHvac") or {}).get("status")
    if hvac:
        state.hvac = {"HEATING": "heating", "COOLING": "cooling"}.get(hvac, "idle")  # type: ignore[assignment]

    info = traits.get(f"{T}Info") or {}
    name = info.get("customName") or (f"{room_name} {kind}" if room_name else kind.capitalize())
    online = (traits.get(f"{T}Connectivity") or {}).get("status", "ONLINE") == "ONLINE"
    room_id = str(parent.get("parent", "")).rsplit("/", 1)[-1] or None
    return SmartDevice(
        id=f"google:{raw_id}",
        vendor="google",
        name=str(name),
        room=room_name,
        room_id=f"google:{room_id}" if room_id else None,
        kind=kind,
        model=str(device.get("type", "")).rsplit(".", 1)[-1].title() or None,
        online=online,
        capabilities=commands,
        state=state,
        updated_at=now(),
    )


class GoogleNestConnector(Connector):
    vendor = "google"
    auth_mode = "oauth"

    def __init__(
        self,
        project_id: str,
        oauth: OAuthClient,
        tokens: TokenSet,
        save_tokens: SaveTokens,
        poll_seconds: int,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        super().__init__(poll_seconds)
        self.project_id = project_id
        self.account = project_id
        self._http = httpx.AsyncClient(timeout=15, transport=transport)
        self._keeper = TokenKeeper(oauth, tokens, save_tokens, self._http)
        self._raw: dict[str, str] = {}  # device id -> full resource name

    async def close(self) -> None:
        await self._http.aclose()

    def token_expires_at(self) -> datetime | None:
        return datetime.fromtimestamp(self._keeper.tokens.expires_at, UTC)

    async def _request(self, method: str, url: str, **kwargs: Any) -> Any:
        for attempt in (0, 1):
            token = await self._keeper.access_token(force=attempt == 1)
            response = await self._http.request(method, url, headers={"Authorization": f"Bearer {token}"}, **kwargs)
            if response.status_code == 401 and attempt == 0:
                continue
            if response.status_code == 400:
                message = ((response.json() if response.content else {}).get("error") or {}).get("message", "")
                raise VendorError("google", message or "invalid command", status_code=400)
            return check_response("google", response)
        return None

    async def refresh(self) -> None:
        body = await self._request("GET", f"{API_URL}/enterprises/{quote(self.project_id)}/devices") or {}
        devices: dict[str, SmartDevice] = {}
        rooms: dict[str, SmartRoom] = {}
        for raw in body.get("devices", []):
            device = normalize_device(raw)
            devices[device.id] = device
            self._raw[device.id] = str(raw.get("name"))
            if device.room_id and device.room:
                room = rooms.setdefault(
                    device.room_id, SmartRoom(id=device.room_id, vendor="google", name=device.room, device_ids=[])
                )
                room.device_ids.append(device.id)
        self.devices, self.rooms = devices, rooms

    async def _command(self, device: SmartDevice, name: str, params: dict[str, Any]) -> None:
        resource = self._raw.get(device.id)
        if not resource or not resource.startswith(f"enterprises/{self.project_id}/devices/"):
            raise AppError(404, "NOT_FOUND", "Device not found")
        await self._request("POST", f"{API_URL}/{resource}:executeCommand", json={"command": name, "params": params})

    async def execute(self, device: SmartDevice, command: Command) -> None:
        if command.type not in device.capabilities:
            raise AppError(400, "NOT_SUPPORTED", f"{device.name} does not support {command.type}")
        state = device.state
        if command.type == "thermostat_mode":
            mode = str(command.value)
            if mode == "eco":
                await self._command(device, f"{C}ThermostatEco.SetMode", {"mode": "MANUAL_ECO"})
            else:
                if state.thermostat_mode == "eco":
                    await self._command(device, f"{C}ThermostatEco.SetMode", {"mode": "OFF"})
                await self._command(device, f"{C}ThermostatMode.SetMode", {"mode": mode.upper()})
            state.thermostat_mode = mode  # type: ignore[assignment]
        elif command.type in ("heat_setpoint", "cool_setpoint"):
            if state.thermostat_mode == "eco":
                raise AppError(409, "ECO_ACTIVE", "Switch off eco mode before changing the setpoint")
            value = float(command.value or 0)
            if state.thermostat_mode == "heatcool":
                heat = value if command.type == "heat_setpoint" else float(state.heat_setpoint or value)
                cool = value if command.type == "cool_setpoint" else float(state.cool_setpoint or value)
                await self._command(
                    device, f"{C}ThermostatTemperatureSetpoint.SetRange", {"heatCelsius": heat, "coolCelsius": cool}
                )
            elif command.type == "heat_setpoint":
                await self._command(device, f"{C}ThermostatTemperatureSetpoint.SetHeat", {"heatCelsius": value})
            else:
                await self._command(device, f"{C}ThermostatTemperatureSetpoint.SetCool", {"coolCelsius": value})
            if command.type == "heat_setpoint":
                state.heat_setpoint = value
            else:
                state.cool_setpoint = value
        else:
            raise AppError(400, "NOT_SUPPORTED", f"{device.name} does not support {command.type}")
        device.updated_at = now()

"""Smart home: devices, rooms and scenes of external ecosystems in one vendor-neutral model."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from app.models.base import ApiModel

Vendor = Literal["hue", "smartthings", "google", "demo"]
DeviceKind = Literal[
    "light", "switch", "plug", "sensor", "thermostat", "lock", "shade", "camera", "doorbell", "display", "other"
]
ConnectorState = Literal["disabled", "unconfigured", "auth_required", "connecting", "connected", "error"]
ThermostatMode = Literal["off", "heat", "cool", "heatcool", "auto", "eco"]
CommandType = Literal[
    "on",
    "off",
    "brightness",
    "color_temp",
    "color",
    "thermostat_mode",
    "heat_setpoint",
    "cool_setpoint",
    "lock",
    "unlock",
    "shade_level",
]

# Ids are "<vendor>:<vendor id>"; vendor ids are uuids or URL-safe strings
ItemId = Annotated[str, StringConstraints(pattern=r"^(hue|smartthings|google|demo):[A-Za-z0-9_.\-]{1,200}$")]
_HEX = re.compile(r"#[0-9a-fA-F]{6}")


class SmartDeviceState(ApiModel):
    """Only the fields a device supports are set."""

    on: bool | None = None
    brightness: float | None = Field(default=None, description="0..100 %")
    color_temp: int | None = Field(default=None, description="Kelvin")
    color_temp_min: int | None = None
    color_temp_max: int | None = None
    color: str | None = Field(default=None, description="#rrggbb")
    temperature: float | None = Field(default=None, description="°C")
    humidity: float | None = None
    illuminance: float | None = Field(default=None, description="lux")
    motion: bool | None = None
    contact: Literal["open", "closed"] | None = None
    battery: float | None = None
    power: float | None = Field(default=None, description="W")
    energy: float | None = Field(default=None, description="kWh")
    thermostat_mode: ThermostatMode | None = None
    thermostat_modes: list[ThermostatMode] | None = None
    heat_setpoint: float | None = None
    cool_setpoint: float | None = None
    hvac: Literal["idle", "heating", "cooling", "off"] | None = None
    lock: Literal["locked", "unlocked", "jammed", "unknown"] | None = None
    shade_level: float | None = Field(default=None, description="0 = closed .. 100 = open")


class SmartDevice(ApiModel):
    id: str
    vendor: Vendor
    name: str
    room: str | None = None
    room_id: str | None = None
    kind: DeviceKind
    model: str | None = None
    online: bool
    capabilities: list[CommandType]
    state: SmartDeviceState
    updated_at: datetime | None = None


class SmartRoom(ApiModel):
    id: str
    vendor: Vendor
    name: str
    device_ids: list[str]
    # Rooms with a native group (Hue grouped_light) switch in one command
    grouped: bool = False


class SmartScene(ApiModel):
    id: str
    vendor: Vendor
    name: str
    room: str | None = None
    colors: list[str] = Field(default_factory=list)


class ConnectorStatus(ApiModel):
    vendor: Vendor
    state: ConnectorState
    message: str | None = None
    devices: int = 0
    last_sync: datetime | None = None
    token_expires_at: datetime | None = None
    auth_mode: Literal["local", "token", "oauth", "demo"] | None = None
    account: str | None = Field(default=None, description="Bridge id, project id or location name")


class Activity(ApiModel):
    at: datetime
    user: str
    target: str
    action: str
    ok: bool
    message: str | None = None


class SmartHomeState(ApiModel):
    connectors: list[ConnectorStatus]
    devices: list[SmartDevice]
    rooms: list[SmartRoom]
    scenes: list[SmartScene]
    activity: list[Activity]


class Command(ApiModel):
    type: CommandType
    value: float | str | None = None

    @model_validator(mode="after")
    def _check_value(self) -> Command:
        ranges = {
            "brightness": (0, 100),
            "color_temp": (1500, 9000),
            "heat_setpoint": (5, 35),
            "cool_setpoint": (5, 35),
            "shade_level": (0, 100),
        }
        if self.type in ranges:
            low, high = ranges[self.type]
            if not isinstance(self.value, int | float) or not low <= self.value <= high:
                raise ValueError(f"{self.type} needs a number between {low} and {high}")
        elif self.type == "color":
            if not isinstance(self.value, str) or not _HEX.fullmatch(self.value):
                raise ValueError("color needs #rrggbb")
        elif self.type == "thermostat_mode":
            if self.value not in ("off", "heat", "cool", "heatcool", "auto", "eco"):
                raise ValueError("unknown thermostat mode")
        elif self.value is not None:
            raise ValueError(f"{self.type} takes no value")
        return self


class RoomCommand(ApiModel):
    type: Literal["on", "off", "brightness"]
    value: float | None = Field(default=None, ge=0, le=100)

    @model_validator(mode="after")
    def _check_value(self) -> RoomCommand:
        if (self.type == "brightness") != (self.value is not None):
            raise ValueError("brightness needs a value, on/off none")
        return self


# -----------------------------------------------------------------------------
# Connections
# -----------------------------------------------------------------------------
class BridgeCandidate(ApiModel):
    id: str
    host: str


class PairRequest(ApiModel):
    host: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9.\-]{1,253}$")]


class PairResult(ApiModel):
    paired: bool
    message: str
    bridge_id: str | None = None


class OAuthStart(ApiModel):
    redirect_uri: Annotated[str, StringConstraints(max_length=300)]


class OAuthStartResult(ApiModel):
    authorize_url: str
    state: str


class OAuthCode(ApiModel):
    state: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_\-]{20,100}$")]
    code: Annotated[str, StringConstraints(min_length=4, max_length=2048, pattern=r"^[A-Za-z0-9_.\-/~%]+$")]

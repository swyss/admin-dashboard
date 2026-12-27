"""Home automation device manager: gateways, controllers, viewers, sensors and actuators."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import Field, field_validator

from .base import ApiModel

DeviceKind = Literal["gateway", "controller", "viewer", "sensor", "actuator"]
Protocol = Literal["zigbee", "zwave", "matter", "thread", "knx", "modbus", "mqtt", "wifi", "bluetooth", "ethernet"]
AutomationStatus = Literal["online", "offline", "disabled", "updating", "restarting"]
EventLevel = Literal["info", "warning", "error"]
ConfigValue = str | int | float | bool

MAX_CONFIG_KEYS = 32
MAX_CONFIG_STRING = 200


class ConfigField(ApiModel):
    key: str
    type: Literal["int", "float", "bool", "string", "select"]
    default: ConfigValue
    min: float | None = None
    max: float | None = None
    step: float | None = None
    unit: str | None = None
    options: list[str] | None = None
    max_length: int | None = None


class DeviceState(ApiModel):
    on: bool | None = None
    level: int | None = Field(default=None, ge=0, le=100)
    setpoint: float | None = Field(default=None, ge=5, le=30)
    value: float | None = None  # sensor reading
    unit: str | None = None
    battery: int | None = Field(default=None, ge=0, le=100)
    rssi: int | None = Field(default=None, ge=-120, le=0)


class AutomationDevice(ApiModel):
    id: int
    name: str
    kind: DeviceKind
    protocol: Protocol
    gateway_id: int | None
    room: str
    manufacturer: str
    model: str
    address: str
    firmware: str
    enabled: bool
    status: AutomationStatus
    config: dict[str, ConfigValue]
    state: DeviceState
    last_seen_at: datetime | None
    created_at: datetime
    updated_at: datetime
    children: int = 0  # devices connected through this gateway


def _check_config(value: dict[str, Any] | None) -> dict[str, Any] | None:
    if value is None:
        return None
    if len(value) > MAX_CONFIG_KEYS:
        raise ValueError(f"at most {MAX_CONFIG_KEYS} configuration keys")
    for key, item in value.items():
        if not (1 <= len(key) <= 40) or not key.replace("_", "").isalnum():
            raise ValueError(f"invalid configuration key {key!r}")
        if isinstance(item, str) and len(item) > MAX_CONFIG_STRING:
            raise ValueError(f"configuration value {key!r} too long")
    return value


class DeviceBase(ApiModel):
    name: str = Field(min_length=1, max_length=80)
    room: str = Field(default="", max_length=80)
    manufacturer: str = Field(default="", max_length=80)
    model: str = Field(default="", max_length=80)
    address: str = Field(default="", max_length=120, pattern=r"^[A-Za-z0-9:._/\-\[\] ]*$")
    gateway_id: int | None = Field(default=None, ge=1)
    enabled: bool = True


class DeviceCreate(DeviceBase):
    kind: DeviceKind
    protocol: Protocol
    firmware: str = Field(default="", max_length=40)
    config: dict[str, ConfigValue] = Field(default_factory=dict)

    _config = field_validator("config")(_check_config)


class DeviceUpdate(ApiModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    room: str | None = Field(default=None, max_length=80)
    manufacturer: str | None = Field(default=None, max_length=80)
    model: str | None = Field(default=None, max_length=80)
    address: str | None = Field(default=None, max_length=120, pattern=r"^[A-Za-z0-9:._/\-\[\] ]*$")
    gateway_id: int | None = Field(default=None, ge=0)  # 0 detaches the device
    enabled: bool | None = None
    config: dict[str, ConfigValue] | None = None

    _config = field_validator("config")(_check_config)


class DeviceControl(ApiModel):
    on: bool | None = None
    level: int | None = Field(default=None, ge=0, le=100)
    setpoint: float | None = Field(default=None, ge=5, le=30)


DeviceAction = Literal["restart", "identify", "firmware-update", "test-connection"]


class DeviceActionRequest(ApiModel):
    action: DeviceAction


class DeviceEvent(ApiModel):
    id: int
    device_id: int | None
    device_name: str
    at: datetime
    actor: str
    action: str
    level: EventLevel
    message: str


class PairingStart(ApiModel):
    gateway_id: int = Field(ge=1)
    duration_seconds: int = Field(default=120, ge=30, le=600)


class PairingCandidate(ApiModel):
    id: str
    kind: DeviceKind
    protocol: Protocol
    manufacturer: str
    model: str
    address: str
    rssi: int


class PairingSession(ApiModel):
    gateway_id: int
    gateway_name: str
    started_at: datetime
    expires_at: datetime
    candidates: list[PairingCandidate]


class PairingAccept(ApiModel):
    candidate_id: str = Field(min_length=1, max_length=40, pattern=r"^[a-z0-9-]+$")
    name: str = Field(min_length=1, max_length=80)
    room: str = Field(default="", max_length=80)


class DeviceSummary(ApiModel):
    total: int
    online: int
    offline: int
    disabled: int
    by_kind: dict[str, int]
    by_protocol: dict[str, int]

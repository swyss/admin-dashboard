from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Literal

from pydantic import Field

from .base import ApiModel


class DeviceStatus(StrEnum):
    ONLINE = "online"
    WARNING = "warning"
    FAULT = "fault"
    OFFLINE = "offline"


class Device(ApiModel):
    id: str
    name: str
    type: Literal["inverter", "battery", "meter", "pump", "sensor"]
    site: str
    status: DeviceStatus
    firmware: str
    last_seen: datetime


class AlarmSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Alarm(ApiModel):
    id: str
    device_id: str
    severity: AlarmSeverity
    message: str
    raised_at: datetime
    acknowledged: bool
    acknowledged_by: str | None


class Kpi(ApiModel):
    devices_total: int
    devices_online: int
    active_alarms: int
    energy_today_kwh: float
    availability_pct: float


class ActivityDay(ApiModel):
    date: date
    count: int = Field(ge=0)


class Telemetry(ApiModel):
    ts: int
    pv_power_kw: float
    grid_power_kw: float = Field(description="Positive = import, negative = export")
    battery_power_kw: float = Field(description="Positive = charging, negative = discharging")
    load_power_kw: float
    soc_pct: float = Field(ge=0, le=100)
    battery_temp_c: float
    tank_level_pct: float = Field(ge=0, le=100)
    pump_running: bool
    valve_open: bool
    pressure_bar: float
    frequency_hz: float
    cell_voltages: list[list[float]]


class TelemetryPoint(ApiModel):
    """Downsampled history point for trends."""

    ts: int
    pv_power_kw: float
    load_power_kw: float
    grid_power_kw: float
    battery_power_kw: float
    soc_pct: float


class ComponentHealth(ApiModel):
    backend: str
    ok: bool


class Health(ApiModel):
    status: Literal["ok", "degraded"]
    version: str
    components: dict[str, ComponentHealth]

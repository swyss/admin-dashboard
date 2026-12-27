"""Process dashboard: simulated batch plant (reactor with feed, dosing, heating and filling line)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import Field

from app.models.base import ApiModel

EquipmentState = Literal["stopped", "starting", "running", "fault", "maintenance"]
LoopMode = Literal["auto", "manual"]
StepState = Literal["pending", "active", "done", "error", "skipped"]
BatchState = Literal["idle", "running", "held", "complete", "aborted"]
PhaseState = Literal["pending", "active", "done", "held", "error"]
Command = Literal["start", "hold", "resume", "abort", "reset"]


class Step(ApiModel):
    id: str
    name: str
    state: StepState
    transition: str | None = None
    elapsed_s: float | None = None
    duration_s: float | None = None


class Interlock(ApiModel):
    id: str
    name: str
    ok: bool
    bypassed: bool = False
    detail: str | None = None


class Loop(ApiModel):
    tag: str
    label: str
    pv: float
    sp: float
    out: float
    mode: LoopMode
    unit: str
    min: float
    max: float
    alarm_high: float | None = None


class Phase(ApiModel):
    id: str
    name: str
    state: PhaseState
    progress: float = Field(ge=0, le=1)


class Batch(ApiModel):
    id: str
    recipe: str
    state: BatchState
    started_at: datetime | None = None
    estimated_end: datetime | None = None
    phases: list[Phase]
    produced: int


class Motor(ApiModel):
    state: EquipmentState
    speed: float
    max_speed: float
    current: float
    rated_current: float
    frequency: float


class Valve(ApiModel):
    position: float
    setpoint: float | None = None
    mode: LoopMode


class Silo(ApiModel):
    level: float
    capacity: float
    filling: bool
    discharging: bool


class Reactor(ApiModel):
    level: float
    capacity: float
    temperature: float
    agitator_running: bool
    agitator_speed: float
    heating: bool
    cooling: bool


class HeatExchanger(ApiModel):
    hot_in: float
    hot_out: float
    cold_in: float
    cold_out: float
    active: bool


class Flow(ApiModel):
    value: float
    total: float


class Conveyor(ApiModel):
    running: bool
    speed: float
    items: int
    jam: bool


class Equipment(ApiModel):
    silo: Silo
    feed_pump: Motor
    feed_flow: Flow
    inlet_valve: Valve
    reactor: Reactor
    agitator: Motor
    heat_exchanger: HeatExchanger
    heating_valve: Valve
    outlet_valve: Valve
    conveyor: Conveyor


class ProcessEvent(ApiModel):
    at: datetime
    user: str
    message: str


class ProcessState(ApiModel):
    enabled: bool
    time_factor: int
    active_step: int
    steps: list[Step]
    start_interlocks: list[Interlock]
    agitator_interlocks: list[Interlock]
    loops: list[Loop]
    batch: Batch
    equipment: Equipment
    events: list[ProcessEvent]


class CommandRequest(ApiModel):
    command: Command


class LoopUpdate(ApiModel):
    mode: LoopMode | None = None
    sp: float | None = Field(default=None, allow_inf_nan=False)
    out: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)


class BypassUpdate(ApiModel):
    bypassed: bool

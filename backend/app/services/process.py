"""Simulated batch plant for the process dashboard.

Plant: silo S-101 (additive), feed pump P-101 with flow controller FIC-101 and
inlet valve, reactor R-101 with agitator M-101, product heating through heat
exchanger WT-101 (valve TV-101, temperature controller TIC-101), cooling jacket
and a filling line (outlet valve, conveyor FB-101).

The sequence follows a GRAFCET step chain. The simulation advances in
simulated seconds (`time_factor` per real second). All methods run on the
event loop thread (async API + background task), so no locking is needed.
"""

from __future__ import annotations

import datetime as dt
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field, replace

from app.core.errors import AppError, not_found
from app.models.process import (
    Batch,
    Command,
    Conveyor,
    Equipment,
    Flow,
    HeatExchanger,
    Interlock,
    Loop,
    LoopMode,
    LoopUpdate,
    Motor,
    Phase,
    ProcessEvent,
    ProcessState,
    Reactor,
    Silo,
    Step,
    StepState,
    Valve,
)

AMBIENT_C = 18.0
HOT_WATER_C = 90.0
COOLING_WATER_C = 12.0
REACTOR_L = 2000.0
SILO_T = 40.0
MAX_FEED_M3H = 20.0
DOSING_S = 40.0
DISCHARGE_LPS = 6.0
LITERS_PER_ITEM = 25.0
EVENT_LIMIT = 50

# Step chain: id, name, transition condition (text for the operator display)
STEPS: tuple[tuple[str, str, str], ...] = (
    ("s0", "Grundstellung", "Start ∧ Freigaben erteilt"),
    ("s1", "Befüllen", "LIT-101 ≥ Füllziel"),
    ("s2", "Dosieren", "Dosierzeit abgelaufen"),
    ("s3", "Aufheizen", "TIC-101 ≥ SP - 0.5 K"),
    ("s4", "Halten", "Haltezeit abgelaufen"),
    ("s5", "Abkühlen", "TIC-101 ≤ 32 °C"),
    ("s6", "Abfüllen", "LIT-101 ≤ 2 %"),
)
# Planned durations (simulated seconds) for the estimate of the batch end
PLANNED_S = {"s1": 420.0, "s2": DOSING_S, "s3": 600.0, "s5": 500.0, "s6": 400.0}


@dataclass(frozen=True)
class ProcessConfig:
    enabled: bool = True
    time_factor: int = 10
    target_temperature: float = 65.0
    hold_seconds: int = 120
    fill_level: float = 60.0


@dataclass
class PiLoop:
    tag: str
    label: str
    unit: str
    min: float
    max: float
    kp: float
    ki: float
    sp: float
    pv: float = 0.0
    out: float = 0.0
    mode: LoopMode = "auto"
    integral: float = 0.0
    alarm_high: float | None = None

    def update(self, dt_s: float, enabled: bool) -> None:
        if self.mode == "manual":
            # Bumpless transfer: keep the integral in line with the manual output
            self.integral = self.out
            return
        if not enabled:
            self.out = 0.0
            self.integral = 0.0
            return
        error = self.sp - self.pv
        self.integral = min(100.0, max(0.0, self.integral + self.ki * error * dt_s))
        self.out = min(100.0, max(0.0, self.kp * error + self.integral))

    def model(self) -> Loop:
        return Loop(
            tag=self.tag,
            label=self.label,
            pv=round(self.pv, 2),
            sp=round(self.sp, 2),
            out=round(self.out, 1),
            mode=self.mode,
            unit=self.unit,
            min=self.min,
            max=self.max,
            alarm_high=self.alarm_high,
        )


@dataclass
class _Plant:
    silo_level: float = 72.0
    silo_filling: bool = False
    volume_l: float = 0.0
    temperature: float = AMBIENT_C
    feed_flow: float = 0.0
    feed_total: float = 18_452.0
    pump_speed: float = 0.0
    agitator_speed: float = 0.0
    inlet: float = 0.0
    outlet: float = 0.0
    cooling: bool = False
    dosing: bool = False
    produced: int = 0
    discharged_l: float = 0.0
    hx_cold_out: float = AMBIENT_C
    hx_hot_out: float = HOT_WATER_C


@dataclass
class _Sequence:
    step: int = 0
    step_time: float = 0.0
    batch_state: str = "idle"
    batch_number: int = 0
    started_at: dt.datetime | None = None
    error_step: int | None = None
    durations: dict[str, float] = field(default_factory=dict)


class ProcessSimulator:
    def __init__(self, config: ProcessConfig, clock: Callable[[], dt.datetime] | None = None) -> None:
        self.config = config
        self._clock = clock or (lambda: dt.datetime.now(dt.UTC))
        self.plant = _Plant()
        self.seq = _Sequence()
        self.fic = PiLoop("FIC-101", "Zulauf", "m³/h", 0, MAX_FEED_M3H, kp=2.0, ki=0.6, sp=12.0)
        self.tic = PiLoop(
            "TIC-101", "Produkttemperatur", "°C", 0, 100, kp=6.0, ki=0.05, sp=config.target_temperature, alarm_high=85.0
        )
        self.tic.pv = AMBIENT_C
        self.bypass: set[str] = set()
        self.events: deque[ProcessEvent] = deque(maxlen=EVENT_LIMIT)
        self._heating_valve = 0.0

    # -- Configuration ------------------------------------------------------------
    def configure(self, config: ProcessConfig) -> None:
        """Live reconfiguration (settings page); a running batch keeps its state."""
        if config.target_temperature != self.config.target_temperature and self.seq.step < 3:
            self.tic.sp = config.target_temperature
        self.config = config

    # -- Interlocks -------------------------------------------------------------------
    def _interlock(self, key: str, name: str, ok: bool, detail: str | None = None) -> Interlock:
        return Interlock(id=key, name=name, ok=ok, bypassed=key in self.bypass and not ok, detail=detail)

    def start_interlocks(self) -> list[Interlock]:
        level = self.level
        return [
            self._interlock("estop", "Not-Halt entriegelt", True),
            self._interlock("manhole", "Mannloch geschlossen", True, "ZS-101"),
            self._interlock(
                "silo",
                "Additiv vorhanden",
                self.plant.silo_level >= 15,
                f"LIT-201 = {self.plant.silo_level:.0f} % (min. 15 %)",
            ),
            self._interlock("reactor", "Reaktor nicht überfüllt", level < 95, f"LIT-101 = {level:.0f} % (max. 95 %)"),
            self._interlock("simulation", "Simulation aktiv", self.config.enabled),
        ]

    def agitator_interlocks(self) -> list[Interlock]:
        level = self.level
        return [
            self._interlock("level", "Füllstand über Rührorgan", level >= 25, f"LIT-101 = {level:.0f} % (min. 25 %)"),
            self._interlock("motor", "Motorschutz", True, "Q-101"),
        ]

    @staticmethod
    def _released(items: list[Interlock]) -> bool:
        return all(i.ok or i.bypassed for i in items)

    @property
    def level(self) -> float:
        return min(100.0, self.plant.volume_l / REACTOR_L * 100)

    # -- Operator actions -----------------------------------------------------------
    def _log(self, user: str, message: str) -> None:
        self.events.appendleft(ProcessEvent(at=self._clock(), user=user, message=message))

    def command(self, command: Command, user: str) -> None:
        state = self.seq.batch_state
        if command == "start":
            if state == "running" or state == "held":
                raise AppError(409, "PROCESS_BUSY", "A batch is already running")
            if state == "aborted":
                raise AppError(409, "PROCESS_ABORTED", "Reset the aborted batch first")
            if not self._released(self.start_interlocks()):
                raise AppError(409, "INTERLOCK", "Start interlocks are not released")
            self.seq = _Sequence(
                step=1,
                batch_state="running",
                batch_number=self.seq.batch_number + 1,
                started_at=self._clock(),
            )
            self.tic.sp = self.config.target_temperature
            self._log(user, f"Charge {self.batch_id} gestartet")
        elif command == "hold":
            if state != "running":
                raise AppError(409, "PROCESS_NOT_RUNNING", "No running batch")
            self.seq.batch_state = "held"
            self._log(user, f"Charge {self.batch_id} angehalten")
        elif command == "resume":
            if state != "held":
                raise AppError(409, "PROCESS_NOT_HELD", "The batch is not held")
            self.seq.batch_state = "running"
            self._log(user, f"Charge {self.batch_id} fortgesetzt")
        elif command == "abort":
            if state not in ("running", "held"):
                raise AppError(409, "PROCESS_NOT_RUNNING", "No running batch")
            self.seq.batch_state = "aborted"
            self.seq.error_step = self.seq.step
            self._log(user, f"Charge {self.batch_id} abgebrochen in Schritt {self.seq.step}")
        elif command == "reset":
            if state != "aborted":
                raise AppError(409, "PROCESS_NOT_ABORTED", "Only an aborted batch can be reset")
            self.seq = replace(self.seq, step=0, step_time=0.0, batch_state="idle", error_step=None)
            self._log(user, "Anlage in Grundstellung")

    def update_loop(self, tag: str, data: LoopUpdate, user: str) -> Loop:
        loop = {self.fic.tag: self.fic, self.tic.tag: self.tic}.get(tag)
        if loop is None:
            raise not_found("Control loop")
        changes = []
        if data.mode is not None and data.mode != loop.mode:
            loop.mode = data.mode
            changes.append(f"Betriebsart {data.mode}")
        if data.sp is not None:
            if not loop.min <= data.sp <= loop.max:
                raise AppError(400, "OUT_OF_RANGE", f"Setpoint must be between {loop.min} and {loop.max}")
            loop.sp = data.sp
            changes.append(f"SP {data.sp:g} {loop.unit}")
        if data.out is not None:
            if loop.mode != "manual":
                raise AppError(409, "NOT_MANUAL", "The output can only be set in manual mode")
            loop.out = data.out
            changes.append(f"OUT {data.out:g} %")
        if changes:
            self._log(user, f"{tag}: " + ", ".join(changes))
        return loop.model()

    def set_bypass(self, key: str, bypassed: bool, user: str) -> None:
        known = {i.id for i in self.start_interlocks() + self.agitator_interlocks()}
        if key not in known:
            raise not_found("Interlock")
        if bypassed:
            self.bypass.add(key)
        else:
            self.bypass.discard(key)
        self._log(user, f"Überbrückung {key} {'gesetzt' if bypassed else 'aufgehoben'}")

    # -- Simulation ---------------------------------------------------------------------
    def tick(self, real_seconds: float) -> None:
        if not self.config.enabled or real_seconds <= 0:
            return
        remaining = real_seconds * self.config.time_factor
        # Sub-steps keep the integration stable for large time factors
        while remaining > 0:
            step = min(1.0, remaining)
            self._advance(step)
            remaining -= step

    def _advance(self, dt_s: float) -> None:
        p, seq = self.plant, self.seq
        running = seq.batch_state == "running"
        step_id = STEPS[seq.step][0] if running else None

        # Actuator commands of the active step
        p.inlet = 100.0 if step_id == "s1" else 0.0
        p.dosing = step_id == "s2"
        p.cooling = step_id == "s5"
        p.outlet = 100.0 if step_id == "s6" else 0.0
        agitate = step_id in ("s2", "s3", "s4", "s5") and self._released(self.agitator_interlocks())

        # Feed: FIC-101 drives the pump speed
        self.fic.update(dt_s, step_id == "s1")
        target_flow = self.fic.out / 100 * MAX_FEED_M3H * (p.inlet / 100)
        p.feed_flow += (target_flow - p.feed_flow) * min(1.0, dt_s / 3)
        if p.feed_flow < 0.05:
            p.feed_flow = 0.0
        self.fic.pv = p.feed_flow
        p.pump_speed = self.fic.out / 100 * 2900 if p.inlet > 0 or self.fic.mode == "manual" else 0.0
        feed_l = p.feed_flow * 1000 / 3600 * dt_s
        p.feed_total += feed_l / 1000
        p.volume_l += feed_l

        # Dosing from the silo; the silo refills itself when low (supplier)
        if p.dosing and p.silo_level > 0:
            p.silo_level = max(0.0, p.silo_level - 0.06 * dt_s)
            p.volume_l += 0.8 * dt_s
        if p.silo_level < 25:
            p.silo_filling = True
        if p.silo_filling:
            p.silo_level = min(95.0, p.silo_level + 0.15 * dt_s)
            if p.silo_level >= 95:
                p.silo_filling = False

        # Heating through WT-101 (product side), TIC-101 drives TV-101
        heat_allowed = step_id in ("s3", "s4")
        self.tic.pv = p.temperature
        self.tic.update(dt_s, heat_allowed)
        valve = self.tic.out if (heat_allowed or self.tic.mode == "manual") and not p.cooling else 0.0
        has_product = p.volume_l > 50
        effect = valve / 100 if has_product else 0.0
        p.hx_cold_out = p.temperature + effect * (HOT_WATER_C - p.temperature) * 0.6
        p.hx_hot_out = HOT_WATER_C - (p.hx_cold_out - p.temperature) * 0.9
        mass_factor = 1200 / max(p.volume_l, 300)
        heat = effect * (HOT_WATER_C - p.temperature) * 0.004 * mass_factor
        loss = (p.temperature - AMBIENT_C) * 0.0004
        cool = (p.temperature - COOLING_WATER_C) * 0.004 * mass_factor if p.cooling else 0.0
        p.temperature += (heat - loss - cool) * dt_s
        self._heating_valve = valve

        # Agitator ramps up / down
        target_rpm = 1450.0 if agitate else 0.0
        p.agitator_speed += (target_rpm - p.agitator_speed) * min(1.0, dt_s / 4)
        if p.agitator_speed < 5:
            p.agitator_speed = 0.0

        # Filling line
        if p.outlet > 0 and p.volume_l > 0:
            out_l = min(p.volume_l, DISCHARGE_LPS * dt_s)
            p.volume_l -= out_l
            p.discharged_l += out_l
            while p.discharged_l >= LITERS_PER_ITEM:
                p.discharged_l -= LITERS_PER_ITEM
                p.produced += 1

        if running:
            seq.step_time += dt_s
            self._transition()

    def _transition(self) -> None:
        p, seq = self.plant, self.seq
        step_id = STEPS[seq.step][0]
        done = {
            "s1": self.level >= self.config.fill_level,
            "s2": seq.step_time >= DOSING_S,
            "s3": p.temperature >= self.tic.sp - 0.5,
            "s4": seq.step_time >= self.config.hold_seconds,
            "s5": p.temperature <= 32.0,
            "s6": self.level <= 2.0,
        }.get(step_id, False)
        if not done:
            return
        seq.durations[step_id] = seq.step_time
        seq.step_time = 0.0
        if seq.step == len(STEPS) - 1:
            seq.step = 0
            seq.batch_state = "complete"
            self._log("system", f"Charge {self.batch_id} abgeschlossen ({p.produced} Gebinde gesamt)")
        else:
            seq.step += 1

    # -- Snapshot ---------------------------------------------------------------------
    @property
    def batch_id(self) -> str:
        return f"B-{self.seq.batch_number:04d}" if self.seq.batch_number else ""

    def _step_state(self, index: int) -> StepState:
        seq = self.seq
        if seq.error_step == index:
            return "error"
        if seq.batch_state in ("running", "held", "aborted"):
            if index < seq.step:
                return "done"
            return "active" if index == seq.step else "pending"
        if seq.batch_state == "complete":
            return "active" if index == 0 else "done"
        return "active" if index == 0 else "pending"

    def _steps(self) -> list[Step]:
        result = []
        for i, (key, name, transition) in enumerate(STEPS):
            state = self._step_state(i)
            planned = self.config.hold_seconds if key == "s4" else PLANNED_S.get(key)
            elapsed = self.seq.step_time if i == self.seq.step and state in ("active", "error") and i > 0 else None
            if state == "done" and key in self.seq.durations:
                elapsed = self.seq.durations[key]
            result.append(
                Step(
                    id=key,
                    name=name,
                    state=state,
                    transition=transition,
                    elapsed_s=round(elapsed, 1) if elapsed is not None else None,
                    duration_s=planned,
                )
            )
        return result

    def _phases(self, steps: list[Step]) -> list[Phase]:
        phases = []
        for step in steps[1:]:
            state = {"done": "done", "active": "active", "error": "error"}.get(step.state, "pending")
            if state == "active" and self.seq.batch_state == "held":
                state = "held"
            progress = 1.0 if state == "done" else 0.0
            if state in ("active", "held") and step.duration_s:
                progress = min(0.99, (step.elapsed_s or 0) / step.duration_s)
            if step.id == "s1" and state in ("active", "held"):
                progress = min(0.99, self.level / max(self.config.fill_level, 1))
            phases.append(Phase(id=step.id, name=step.name, state=state, progress=round(progress, 3)))
        return phases

    def _estimated_end(self) -> dt.datetime | None:
        if self.seq.batch_state != "running" or self.config.time_factor <= 0:
            return None
        remaining = 0.0
        for i, (key, _name, _t) in enumerate(STEPS):
            planned = float(self.config.hold_seconds) if key == "s4" else PLANNED_S.get(key, 0.0)
            if i == self.seq.step:
                remaining += max(0.0, planned - self.seq.step_time)
            elif i > self.seq.step:
                remaining += planned
        return self._clock() + dt.timedelta(seconds=remaining / self.config.time_factor)

    def snapshot(self) -> ProcessState:
        p = self.plant
        steps = self._steps()
        pump_running = p.pump_speed > 1
        agitator_running = p.agitator_speed > 1
        heating_valve = self._heating_valve
        return ProcessState(
            enabled=self.config.enabled,
            time_factor=self.config.time_factor,
            active_step=self.seq.step,
            steps=steps,
            start_interlocks=self.start_interlocks(),
            agitator_interlocks=self.agitator_interlocks(),
            loops=[self.fic.model(), self.tic.model()],
            batch=Batch(
                id=self.batch_id,
                recipe="Joghurt nature 1.5 %",
                state=self.seq.batch_state,
                started_at=self.seq.started_at,
                estimated_end=self._estimated_end(),
                phases=self._phases(steps),
                produced=p.produced,
            ),
            equipment=Equipment(
                silo=Silo(level=round(p.silo_level, 1), capacity=SILO_T, filling=p.silo_filling, discharging=p.dosing),
                feed_pump=Motor(
                    state="running" if pump_running else "stopped",
                    speed=round(p.pump_speed),
                    max_speed=2900,
                    current=round(1.2 + p.pump_speed / 2900 * 9.5, 1) if pump_running else 0.0,
                    rated_current=11.0,
                    frequency=round(p.pump_speed / 2900 * 50, 1),
                ),
                feed_flow=Flow(value=round(p.feed_flow, 2), total=round(p.feed_total, 1)),
                inlet_valve=Valve(position=p.inlet, setpoint=p.inlet, mode="auto"),
                reactor=Reactor(
                    level=round(self.level, 1),
                    capacity=REACTOR_L,
                    temperature=round(p.temperature, 1),
                    agitator_running=agitator_running,
                    agitator_speed=round(p.agitator_speed / 1450 * 90),
                    heating=heating_valve > 1,
                    cooling=p.cooling,
                ),
                agitator=Motor(
                    state="running" if agitator_running else "stopped",
                    speed=round(p.agitator_speed),
                    max_speed=1450,
                    current=round(2.0 + p.agitator_speed / 1450 * 5.5, 1) if agitator_running else 0.0,
                    rated_current=8.0,
                    frequency=round(p.agitator_speed / 1450 * 50, 1),
                ),
                heat_exchanger=HeatExchanger(
                    hot_in=HOT_WATER_C,
                    hot_out=round(p.hx_hot_out, 1),
                    cold_in=round(p.temperature, 1),
                    cold_out=round(p.hx_cold_out, 1),
                    active=heating_valve > 1 and p.volume_l > 50,
                ),
                heating_valve=Valve(
                    position=round(heating_valve, 1), setpoint=round(self.tic.out, 1), mode=self.tic.mode
                ),
                outlet_valve=Valve(position=p.outlet, setpoint=p.outlet, mode="auto"),
                conveyor=Conveyor(
                    running=p.outlet > 0,
                    speed=0.8 if p.outlet > 0 else 0.0,
                    items=min(8, 2 + p.produced % 6) if p.outlet > 0 else 0,
                    jam=False,
                ),
            ),
            events=list(self.events),
        )

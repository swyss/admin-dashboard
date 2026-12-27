"""Plausible energy/process data generator (stands in for MQTT/OPC UA ingest).

Time is accelerated: a simulated day passes in ten minutes.
"""

from __future__ import annotations

import asyncio
import contextlib
import math
import random
import threading
import time
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta

from app.models.dashboard import (
    ActivityDay,
    Alarm,
    AlarmSeverity,
    Device,
    DeviceStatus,
    Kpi,
    Telemetry,
)

BATTERY_CAPACITY_KWH = 40.0
MAX_ALARMS = 200
SIM_HOURS_PER_TICK = 144 / 3600
SITES = ("Zürich", "Bern", "Basel", "Luzern")
DEVICE_TYPES = ("inverter", "battery", "meter", "pump", "sensor")
ALARM_MESSAGES: dict[AlarmSeverity, tuple[str, ...]] = {
    AlarmSeverity.INFO: ("Firmware update available", "Scheduled maintenance due", "Communication restored"),
    AlarmSeverity.WARNING: ("Temperature above threshold", "Cell voltage imbalance", "Pressure deviation"),
    AlarmSeverity.CRITICAL: ("Inverter fault", "Communication lost", "Overcurrent protection tripped"),
}


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


class Simulator:
    def __init__(self, seed: int = 42, clock: Callable[[], float] = time.time) -> None:
        self._rand = random.Random(seed)
        self._clock = clock
        self._lock = threading.Lock()
        self._alarm_seq = 0
        self._alarms: list[Alarm] = []
        self._devices = self._create_devices(24)
        self._activity = self._create_activity(365)
        for _ in range(6):
            self._raise_alarm()
        self._state = self._initial_telemetry()
        self._subscribers: set[asyncio.Queue[Telemetry]] = set()
        self._task: asyncio.Task[None] | None = None

    # -------------------------------------------------------------------------
    # Lifecycle / pub-sub
    # -------------------------------------------------------------------------
    def start(self, interval_seconds: float) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._run(interval_seconds), name="simulator")

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None

    def subscribe(self) -> asyncio.Queue[Telemetry]:
        queue: asyncio.Queue[Telemetry] = asyncio.Queue(maxsize=10)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[Telemetry]) -> None:
        self._subscribers.discard(queue)

    async def _run(self, interval: float) -> None:
        while True:
            await asyncio.sleep(interval)
            sample = self.tick()
            for queue in list(self._subscribers):
                if queue.full():  # slow consumer: drop oldest sample
                    with contextlib.suppress(asyncio.QueueEmpty):
                        queue.get_nowait()
                queue.put_nowait(sample)

    # -------------------------------------------------------------------------
    # Queries
    # -------------------------------------------------------------------------
    def latest(self) -> Telemetry:
        return self._state

    def devices(self) -> list[Device]:
        with self._lock:
            return [d.model_copy() for d in self._devices]

    def alarms(self) -> list[Alarm]:
        with self._lock:
            return sorted((a.model_copy() for a in self._alarms), key=lambda a: a.raised_at, reverse=True)

    def activity(self) -> list[ActivityDay]:
        return list(self._activity)

    def kpis(self) -> Kpi:
        with self._lock:
            online = sum(d.status in (DeviceStatus.ONLINE, DeviceStatus.WARNING) for d in self._devices)
            return Kpi(
                devices_total=len(self._devices),
                devices_online=online,
                active_alarms=sum(not a.acknowledged for a in self._alarms),
                energy_today_kwh=round(180 + self._rand.random() * 40, 1),
                availability_pct=round(online / len(self._devices) * 100, 1),
            )

    def acknowledge(self, alarm_id: str, username: str) -> Alarm | None:
        with self._lock:
            alarm = next((a for a in self._alarms if a.id == alarm_id), None)
            if alarm is None:
                return None
            if not alarm.acknowledged:  # idempotent: first acknowledger wins
                alarm.acknowledged = True
                alarm.acknowledged_by = username
            return alarm.model_copy()

    # -------------------------------------------------------------------------
    # Simulation step
    # -------------------------------------------------------------------------
    def tick(self) -> Telemetry:
        r = self._rand
        prev = self._state
        now = self._clock()
        day_fraction = (now % 600) / 600
        sun = max(0.0, math.sin((day_fraction - 0.25) * 2 * math.pi))
        pv = round(_clamp(sun * 12 + (r.random() - 0.5) * 0.8, 0, 14), 2)
        load = round(_clamp(prev.load_power_kw + (r.random() - 0.5) * 0.8, 1.5, 9), 2)

        battery = _clamp(pv - load, -5, 5)
        if (prev.soc_pct >= 99 and battery > 0) or (prev.soc_pct <= 5 and battery < 0):
            battery = 0.0
        battery = round(battery, 2)
        soc = _clamp(prev.soc_pct + battery * SIM_HOURS_PER_TICK / BATTERY_CAPACITY_KWH * 100, 0, 100)
        grid = round(load - pv + battery, 2)

        pump = True if prev.tank_level_pct < 30 else False if prev.tank_level_pct > 85 else prev.pump_running
        tank = _clamp(prev.tank_level_pct + (1.2 if pump else -0.6) + (r.random() - 0.5) * 0.3, 0, 100)

        with self._lock:
            if r.random() < 0.02:
                self._raise_alarm()
            if r.random() < 0.05:
                self._mutate_device()

        self._state = Telemetry(
            ts=int(now * 1000),
            pv_power_kw=pv,
            load_power_kw=load,
            battery_power_kw=battery,
            grid_power_kw=grid,
            soc_pct=round(soc, 1),
            battery_temp_c=round(
                _clamp(prev.battery_temp_c + abs(battery) * 0.02 - 0.05 + (r.random() - 0.5) * 0.2, 18, 48), 1
            ),
            tank_level_pct=round(tank, 1),
            pump_running=pump,
            valve_open=not pump and tank > 40,
            pressure_bar=round(4 + r.random() * 0.6 if pump else 1.2 + r.random() * 0.3, 2),
            frequency_hz=round(50 + (r.random() - 0.5) * 0.08, 3),
            cell_voltages=[
                [round(_clamp(v + (r.random() - 0.5) * 0.01, 3.1, 3.5), 3) for v in row] for row in prev.cell_voltages
            ],
        )
        return self._state

    # -------------------------------------------------------------------------
    # Seed data
    # -------------------------------------------------------------------------
    def _initial_telemetry(self) -> Telemetry:
        return Telemetry(
            ts=int(self._clock() * 1000),
            pv_power_kw=4,
            grid_power_kw=0,
            battery_power_kw=0,
            load_power_kw=4,
            soc_pct=62,
            battery_temp_c=26,
            tank_level_pct=55,
            pump_running=False,
            valve_open=True,
            pressure_bar=1.3,
            frequency_hz=50,
            cell_voltages=[[round(3.28 + self._rand.random() * 0.06, 3) for _ in range(12)] for _ in range(4)],
        )

    def _now(self) -> datetime:
        return datetime.fromtimestamp(self._clock(), UTC)

    def _create_devices(self, count: int) -> list[Device]:
        devices = []
        for i in range(count):
            kind = DEVICE_TYPES[i % len(DEVICE_TYPES)]
            r = self._rand.random()
            status = (
                DeviceStatus.ONLINE
                if r < 0.75
                else DeviceStatus.WARNING
                if r < 0.87
                else DeviceStatus.OFFLINE
                if r < 0.95
                else DeviceStatus.FAULT
            )
            devices.append(
                Device(
                    id=f"dev-{i + 1:03d}",
                    name=f"{kind.capitalize()} {i // len(DEVICE_TYPES) + 1}",
                    type=kind,
                    site=SITES[i % len(SITES)],
                    status=status,
                    firmware=f"{1 + self._rand.randrange(3)}.{self._rand.randrange(10)}.{self._rand.randrange(20)}",
                    last_seen=self._now() - timedelta(seconds=self._rand.randrange(3600)),
                )
            )
        return devices

    def _create_activity(self, days: int) -> list[ActivityDay]:
        today = self._now().date()
        result = []
        for i in range(days):
            day: date = today - timedelta(days=days - 1 - i)
            base = 0.3 if day.weekday() >= 5 else 1.0
            r = self._rand.random()
            result.append(ActivityDay(date=day, count=0 if r < 0.2 else int(r * 12 * base)))
        return result

    def _raise_alarm(self) -> None:
        r = self._rand.random()
        severity = AlarmSeverity.INFO if r < 0.5 else AlarmSeverity.WARNING if r < 0.85 else AlarmSeverity.CRITICAL
        device = self._rand.choice(self._devices)
        self._alarm_seq += 1
        self._alarms.append(
            Alarm(
                id=f"alm-{self._alarm_seq}",
                device_id=device.id,
                severity=severity,
                message=self._rand.choice(ALARM_MESSAGES[severity]),
                raised_at=self._now() - timedelta(seconds=self._rand.randrange(60)),
                acknowledged=False,
                acknowledged_by=None,
            )
        )
        if len(self._alarms) > MAX_ALARMS:
            self._alarms.pop(0)

    def _mutate_device(self) -> None:
        device = self._rand.choice(self._devices)
        r = self._rand.random()
        device.status = (
            DeviceStatus.ONLINE
            if r < 0.8
            else DeviceStatus.WARNING
            if r < 0.92
            else DeviceStatus.OFFLINE
            if r < 0.97
            else DeviceStatus.FAULT
        )
        device.last_seen = self._now()

"""Device manager (PostgreSQL): inventory, configuration, control, pairing and audit log.

AutomationDevice communication is simulated (heartbeat, actions, pairing discovery); the
service boundary (`DeviceService`) is where a real protocol adapter plugs in.
"""

from __future__ import annotations

import logging
import random
import secrets
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import Row, delete, func, insert, select, update
from sqlalchemy.engine import Connection

from app.core.errors import AppError, not_found
from app.models.devices import (
    AutomationDevice,
    AutomationStatus,
    ConfigField,
    ConfigValue,
    DeviceAction,
    DeviceControl,
    DeviceCreate,
    DeviceEvent,
    DeviceState,
    DeviceSummary,
    DeviceUpdate,
    EventLevel,
    PairingCandidate,
    PairingSession,
)
from app.services.db import Database, device_events, devices

logger = logging.getLogger(__name__)

OFFLINE_AFTER_SECONDS = 120
PHASE_SECONDS = {"restart": 8, "firmware-update": 20}
MAX_EVENTS = 5000

# -----------------------------------------------------------------------------
# Configuration schemas per device kind (validated on create/update)
# -----------------------------------------------------------------------------
CONFIG_SCHEMAS: dict[str, list[ConfigField]] = {
    "gateway": [
        ConfigField(key="channel", type="int", default=15, min=11, max=26),
        ConfigField(key="permit_join_seconds", type="int", default=120, min=30, max=600, unit="s"),
        ConfigField(key="poll_interval", type="int", default=30, min=1, max=3600, unit="s"),
        ConfigField(key="encryption", type="bool", default=True),
        ConfigField(key="log_level", type="select", default="info", options=["error", "warning", "info", "debug"]),
    ],
    "controller": [
        ConfigField(key="poll_interval", type="int", default=10, min=1, max=3600, unit="s"),
        ConfigField(key="scenes_enabled", type="bool", default=True),
        ConfigField(key="failsafe", type="select", default="hold", options=["hold", "off", "default"]),
        ConfigField(key="default_setpoint", type="float", default=21.0, min=5, max=30, step=0.5, unit="°C"),
    ],
    "viewer": [
        ConfigField(
            key="dashboard",
            type="select",
            default="home",
            options=["home", "weather", "network", "system", "devices", "relationship"],
        ),
        ConfigField(key="brightness", type="int", default=70, min=0, max=100, unit="%"),
        ConfigField(key="screen_timeout", type="int", default=300, min=0, max=3600, unit="s"),
        ConfigField(key="kiosk", type="bool", default=True),
        ConfigField(key="theme", type="select", default="auto", options=["auto", "light", "dark"]),
    ],
    "sensor": [
        ConfigField(key="report_interval", type="int", default=60, min=10, max=3600, unit="s"),
        ConfigField(key="offset", type="float", default=0.0, min=-10, max=10, step=0.1),
        ConfigField(key="unit", type="string", default="°C", max_length=12),
        ConfigField(key="alarm_high", type="float", default=30.0, min=-50, max=150, step=0.5),
    ],
    "actuator": [
        ConfigField(key="power_on_state", type="select", default="last", options=["on", "off", "last"]),
        ConfigField(key="max_level", type="int", default=100, min=1, max=100, unit="%"),
        ConfigField(key="transition", type="float", default=0.5, min=0, max=10, step=0.1, unit="s"),
        ConfigField(key="invert", type="bool", default=False),
    ],
}

CONTROLLABLE = {"actuator", "controller", "viewer"}
GATEWAYLESS_PROTOCOLS = {"wifi", "ethernet", "mqtt"}

_TEMPLATES: dict[str, list[tuple[str, str, str]]] = {
    "zigbee": [
        ("sensor", "Aqara", "Temperatur-/Feuchtesensor"),
        ("actuator", "IKEA", "Tradfri LED"),
        ("sensor", "Philips", "Hue Motion"),
    ],
    "zwave": [("actuator", "Fibaro", "Wall Plug"), ("sensor", "Aeotec", "Multisensor 7")],
    "matter": [("actuator", "Eve", "Energy"), ("controller", "Eve", "Thermo")],
    "thread": [("sensor", "Eve", "Door & Window"), ("actuator", "Nanoleaf", "Essentials")],
    "knx": [
        ("actuator", "MDT", "Schaltaktor 8-fach"),
        ("controller", "Gira", "Tastsensor 4"),
        ("viewer", "Gira", "G1"),
    ],
    "modbus": [("sensor", "Eastron", "SDM630"), ("actuator", "Wago", "750-530")],
    "bluetooth": [("sensor", "Xiaomi", "LYWSD03MMC")],
}


def config_defaults(kind: str) -> dict[str, ConfigValue]:
    return {f.key: f.default for f in CONFIG_SCHEMAS[kind]}


def validate_config(
    kind: str, values: dict[str, ConfigValue], base: dict[str, ConfigValue] | None = None
) -> dict[str, ConfigValue]:
    """Merges onto defaults (or the current config) and validates types, ranges and options."""
    fields = {f.key: f for f in CONFIG_SCHEMAS[kind]}
    merged = dict(base if base is not None else config_defaults(kind))
    for key, value in values.items():
        spec = fields.get(key)
        if spec is None:
            raise AppError(400, "VALIDATION_ERROR", f"config.{key}: unknown setting for {kind}")
        merged[key] = _coerce(spec, value)
    return merged


def _coerce(spec: ConfigField, value: ConfigValue) -> ConfigValue:
    def fail(reason: str) -> AppError:
        return AppError(400, "VALIDATION_ERROR", f"config.{spec.key}: {reason}")

    if spec.type == "bool":
        if not isinstance(value, bool):
            raise fail("must be a boolean")
        return value
    if spec.type in ("int", "float"):
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise fail("must be a number")
        if spec.type == "int" and not float(value).is_integer():
            raise fail("must be an integer")
        number: int | float = int(value) if spec.type == "int" else float(value)
        if (spec.min is not None and number < spec.min) or (spec.max is not None and number > spec.max):
            raise fail(f"must be between {spec.min:g} and {spec.max:g}")
        return number
    if not isinstance(value, str):
        raise fail("must be text")
    if spec.type == "select" and value not in (spec.options or []):
        raise fail(f"must be one of {', '.join(spec.options or [])}")
    if spec.max_length is not None and len(value) > spec.max_length:
        raise fail(f"at most {spec.max_length} characters")
    return value


@dataclass
class _Pairing:
    gateway_id: int
    gateway_name: str
    started_at: datetime
    expires_at: datetime
    candidates: dict[str, PairingCandidate] = field(default_factory=dict)


class DeviceService:
    def __init__(self, db: Database, *, clock: Callable[[], float] = time.time, seed: int | None = None) -> None:
        self._db = db
        self._clock = clock
        self._random = random.Random(seed)  # noqa: S311 - simulation only
        self._pairings: dict[int, _Pairing] = {}

    def now(self) -> datetime:
        return datetime.fromtimestamp(self._clock(), UTC)

    # -------------------------------------------------------------------------
    # Queries
    # -------------------------------------------------------------------------
    def all(self) -> list[AutomationDevice]:
        with self._db.begin() as conn:
            rows = conn.execute(select(devices).order_by(devices.c.kind, func.lower(devices.c.name))).all()
            counts = dict(
                conn.execute(
                    select(devices.c.gateway_id, func.count())
                    .where(devices.c.gateway_id.is_not(None))
                    .group_by(devices.c.gateway_id)
                ).all()
            )
        return [self._to_model(r, counts.get(r.id, 0)) for r in rows]

    def get(self, device_id: int) -> AutomationDevice:
        with self._db.begin() as conn:
            return self._get(conn, device_id)

    def summary(self) -> DeviceSummary:
        items = self.all()
        status = Counter(d.status for d in items)
        return DeviceSummary(
            total=len(items),
            online=status["online"] + status["updating"] + status["restarting"],
            offline=status["offline"],
            disabled=status["disabled"],
            by_kind=dict(Counter(d.kind for d in items)),
            by_protocol=dict(Counter(d.protocol for d in items)),
        )

    def events(self, limit: int = 100, device_id: int | None = None) -> list[DeviceEvent]:
        query = select(device_events).order_by(device_events.c.at.desc(), device_events.c.id.desc()).limit(limit)
        if device_id is not None:
            query = query.where(device_events.c.device_id == device_id)
        with self._db.begin() as conn:
            rows = conn.execute(query).all()
        return [
            DeviceEvent(
                id=r.id,
                device_id=r.device_id,
                device_name=r.device_name,
                at=r.at,
                actor=r.actor,
                action=r.action,
                level=r.level,
                message=r.message,
            )
            for r in rows
        ]

    # -------------------------------------------------------------------------
    # Inventory (administrators)
    # -------------------------------------------------------------------------
    def create(self, data: DeviceCreate, actor: str) -> AutomationDevice:
        config = validate_config(data.kind, data.config)
        with self._db.begin() as conn:
            self._check_gateway(conn, data.gateway_id, data.kind, data.protocol, None)
            device_id = conn.execute(
                insert(devices)
                .values(
                    name=data.name,
                    kind=data.kind,
                    protocol=data.protocol,
                    gateway_id=data.gateway_id,
                    room=data.room,
                    manufacturer=data.manufacturer,
                    model=data.model,
                    address=data.address,
                    firmware=data.firmware,
                    enabled=data.enabled,
                    config=config,
                    state=_initial_state(data.kind),
                    last_seen_at=self.now() if data.enabled else None,
                )
                .returning(devices.c.id)
            ).scalar_one()
            self._log(conn, device_id, data.name, actor, "create", f"{data.kind} ({data.protocol}) angelegt")
            return self._get(conn, device_id)

    def update(self, device_id: int, patch: DeviceUpdate, actor: str) -> AutomationDevice:
        with self._db.begin() as conn:
            row = self._row(conn, device_id)
            values: dict[str, Any] = {
                k: v
                for k, v in patch.model_dump(exclude_unset=True, exclude={"config", "gateway_id"}).items()
                if v is not None
            }
            changes = sorted(values)
            if "gateway_id" in patch.model_fields_set:
                gateway = patch.gateway_id or None
                self._check_gateway(conn, gateway, row.kind, row.protocol, device_id)
                values["gateway_id"] = gateway
                changes.append("gateway")
            if patch.config is not None:
                values["config"] = validate_config(row.kind, patch.config, row.config)
                changes.append("config")
            if not values:
                return self._get(conn, device_id)
            values["updated_at"] = self.now()
            if values.get("enabled") is True and not row.enabled:
                values["last_seen_at"] = self.now()
            conn.execute(update(devices).where(devices.c.id == device_id).values(**values))
            self._log(conn, device_id, values.get("name", row.name), actor, "update", "Geändert: " + ", ".join(changes))
            return self._get(conn, device_id)

    def delete(self, device_id: int, actor: str) -> None:
        with self._db.begin() as conn:
            row = self._row(conn, device_id)
            children = conn.execute(select(func.count()).where(devices.c.gateway_id == device_id)).scalar_one()
            conn.execute(delete(devices).where(devices.c.id == device_id))
            message = "Gelöscht" + (f" ({children} Geräte vom Gateway getrennt)" if children else "")
            self._log(conn, None, row.name, actor, "delete", message, "warning")
        self._pairings.pop(device_id, None)

    # -------------------------------------------------------------------------
    # Operation (controllers and administrators)
    # -------------------------------------------------------------------------
    def control(self, device_id: int, command: DeviceControl, actor: str) -> AutomationDevice:
        with self._db.begin() as conn:
            row = self._row(conn, device_id)
            if row.kind not in CONTROLLABLE:
                raise AppError(409, "NOT_CONTROLLABLE", "This device cannot be controlled")
            status = self._status(row)
            if status != "online":
                raise AppError(409, "DEVICE_UNAVAILABLE", f"AutomationDevice is {status}")
            state = dict(row.state)
            parts = []
            for key, value in command.model_dump(exclude_none=True).items():
                if key == "level":
                    value = min(int(value), int(row.config.get("max_level", 100)))
                state[key] = value
                parts.append(f"{key}={value}")
            if not parts:
                raise AppError(400, "VALIDATION_ERROR", "No command given")
            conn.execute(update(devices).where(devices.c.id == device_id).values(state=state, last_seen_at=self.now()))
            self._log(conn, device_id, row.name, actor, "control", "Befehl: " + ", ".join(parts))
            return self._get(conn, device_id)

    def action(self, device_id: int, action: DeviceAction, actor: str) -> AutomationDevice:
        with self._db.begin() as conn:
            row = self._row(conn, device_id)
            status = self._status(row)
            if status in ("disabled", "updating", "restarting"):
                raise AppError(409, "DEVICE_BUSY", f"AutomationDevice is {status}")
            state = dict(row.state)
            level: EventLevel = "info"
            if action == "test-connection":
                ok = status == "online"
                rssi = state.get("rssi")
                message = f"Verbindungstest {'erfolgreich' if ok else 'fehlgeschlagen'}" + (
                    f" (RSSI {rssi} dBm)" if ok and rssi else ""
                )
                level = "info" if ok else "error"
            elif action == "identify":
                if status != "online":
                    raise AppError(409, "DEVICE_UNAVAILABLE", "AutomationDevice is offline")
                message = "Identifizieren (Gerät blinkt 10 s)"
            else:
                if status != "online":
                    raise AppError(409, "DEVICE_UNAVAILABLE", "AutomationDevice is offline")
                state["phase"] = "updating" if action == "firmware-update" else "restarting"
                state["phase_until"] = self._clock() + PHASE_SECONDS[action]
                message = "Firmware-Update gestartet" if action == "firmware-update" else "Neustart ausgelöst"
                level = "warning"
            conn.execute(update(devices).where(devices.c.id == device_id).values(state=state))
            self._log(conn, device_id, row.name, actor, action, message, level)
            return self._get(conn, device_id)

    # -------------------------------------------------------------------------
    # Pairing (administrators)
    # -------------------------------------------------------------------------
    def start_pairing(self, gateway_id: int, duration: int, actor: str) -> PairingSession:
        with self._db.begin() as conn:
            row = self._row(conn, gateway_id)
            if row.kind != "gateway":
                raise AppError(409, "NOT_A_GATEWAY", "Pairing requires a gateway")
            if self._status(row) != "online":
                raise AppError(409, "DEVICE_UNAVAILABLE", "Gateway is not online")
            now = self.now()
            pairing = _Pairing(gateway_id, row.name, now, now + timedelta(seconds=duration))
            for kind, manufacturer, model in _TEMPLATES.get(row.protocol, [])[:3]:
                cid = secrets.token_hex(4)
                pairing.candidates[cid] = PairingCandidate(
                    id=cid,
                    kind=kind,
                    protocol=row.protocol,
                    manufacturer=manufacturer,
                    model=model,
                    address=_address(row.protocol),
                    rssi=self._random.randint(-85, -45),
                )
            self._pairings[gateway_id] = pairing
            self._log(conn, gateway_id, row.name, actor, "pairing", f"Anlernmodus für {duration} s geöffnet")
        return self._session(pairing)

    def pairing(self, gateway_id: int) -> PairingSession | None:
        pairing = self._pairings.get(gateway_id)
        if pairing is None or pairing.expires_at < self.now():
            self._pairings.pop(gateway_id, None)
            return None
        return self._session(pairing)

    def stop_pairing(self, gateway_id: int, actor: str) -> None:
        pairing = self._pairings.pop(gateway_id, None)
        if pairing is not None:
            with self._db.begin() as conn:
                self._log(conn, gateway_id, pairing.gateway_name, actor, "pairing", "Anlernmodus beendet")

    def accept(self, gateway_id: int, candidate_id: str, name: str, room: str, actor: str) -> AutomationDevice:
        pairing = self._pairings.get(gateway_id)
        if pairing is None or pairing.expires_at < self.now():
            raise AppError(409, "PAIRING_CLOSED", "Pairing mode is not active")
        candidate = pairing.candidates.pop(candidate_id, None)
        if candidate is None:
            raise not_found("Pairing candidate")
        device = self.create(
            DeviceCreate(
                name=name,
                kind=candidate.kind,
                protocol=candidate.protocol,
                gateway_id=gateway_id,
                room=room,
                manufacturer=candidate.manufacturer,
                model=candidate.model,
                address=candidate.address,
                firmware="1.0.0",
            ),
            actor,
        )
        with self._db.begin() as conn:
            state = dict(_initial_state(candidate.kind), rssi=candidate.rssi)
            conn.execute(update(devices).where(devices.c.id == device.id).values(state=state))
            self._log(conn, gateway_id, pairing.gateway_name, actor, "pairing", f"Gerät {name} angelernt")
            return self._get(conn, device.id)

    # -------------------------------------------------------------------------
    # Simulation: heartbeat, sensor values, finishing restarts/updates
    # -------------------------------------------------------------------------
    def tick(self) -> None:
        now = self._clock()
        stamp = self.now()
        with self._db.begin() as conn:
            rows = conn.execute(select(devices)).all()
            enabled = {r.id: r.enabled for r in rows}
            for row in rows:
                if not row.enabled or (row.gateway_id is not None and not enabled.get(row.gateway_id, False)):
                    continue
                state = dict(row.state)
                values: dict[str, Any] = {}
                phase_until = state.get("phase_until")
                if isinstance(phase_until, int | float) and phase_until <= now:
                    phase = state.pop("phase", None)
                    state.pop("phase_until", None)
                    if phase == "updating":
                        values["firmware"] = _bump(row.firmware)
                        self._log(
                            conn,
                            row.id,
                            row.name,
                            "system",
                            "firmware-update",
                            f"Firmware {values['firmware']} installiert",
                        )
                    else:
                        self._log(conn, row.id, row.name, "system", "restart", "Neustart abgeschlossen")
                if state.get("unreachable"):
                    if values:
                        values["state"] = state
                        conn.execute(update(devices).where(devices.c.id == row.id).values(**values))
                    continue
                if row.kind == "sensor" and isinstance(state.get("value"), int | float):
                    state["value"] = round(float(state["value"]) + self._random.uniform(-0.3, 0.3), 1)
                values.update(state=state, last_seen_at=stamp)
                conn.execute(update(devices).where(devices.c.id == row.id).values(**values))
            self._prune(conn)

    # -------------------------------------------------------------------------
    # Demo data
    # -------------------------------------------------------------------------
    def seed_demo(self) -> bool:
        with self._db.begin() as conn:
            if conn.execute(select(func.count()).select_from(devices)).scalar_one() > 0:
                return False
        actor = "system"
        zigbee = self.create(
            DeviceCreate(
                name="Zigbee Koordinator",
                kind="gateway",
                protocol="zigbee",
                room="Technik",
                manufacturer="Dresden Elektronik",
                model="ConBee III",
                address="00:21:2e:ff:ff:0a:11:42",
                firmware="2.27.4",
            ),
            actor,
        )
        knx = self.create(
            DeviceCreate(
                name="KNX IP Router",
                kind="gateway",
                protocol="knx",
                room="Technik",
                manufacturer="Weinzierl",
                model="KNX IP Router 752",
                address="192.168.1.20",
                firmware="1.4.2",
            ),
            actor,
        )
        modbus = self.create(
            DeviceCreate(
                name="Modbus Gateway",
                kind="gateway",
                protocol="modbus",
                room="Keller",
                manufacturer="Waveshare",
                model="RS485 to ETH",
                address="192.168.1.30:502",
                firmware="3.1.0",
            ),
            actor,
        )
        demo = [
            DeviceCreate(
                name="Wohnzimmer Klima",
                kind="sensor",
                protocol="zigbee",
                gateway_id=zigbee.id,
                room="Wohnzimmer",
                manufacturer="Aqara",
                model="WSDCGQ11LM",
                address="0x00158d0001a2b3c4",
                firmware="1.0.3",
            ),
            DeviceCreate(
                name="Stehlampe",
                kind="actuator",
                protocol="zigbee",
                gateway_id=zigbee.id,
                room="Wohnzimmer",
                manufacturer="IKEA",
                model="Tradfri LED1836G9",
                address="0x000d6ffffe1a2b3c",
                firmware="2.3.087",
            ),
            DeviceCreate(
                name="Bewegungsmelder Flur",
                kind="sensor",
                protocol="zigbee",
                gateway_id=zigbee.id,
                room="Flur",
                manufacturer="Philips",
                model="Hue Motion SML001",
                address="0x0017880103a4b5c6",
                firmware="6.1.1.27575",
                config={"unit": "lx", "report_interval": 30},
            ),
            DeviceCreate(
                name="Raumcontroller Büro",
                kind="controller",
                protocol="knx",
                gateway_id=knx.id,
                room="Büro",
                manufacturer="MDT",
                model="SCN-RTR55S",
                address="1.1.12",
                firmware="1.2",
            ),
            DeviceCreate(
                name="Storen Süd",
                kind="actuator",
                protocol="knx",
                gateway_id=knx.id,
                room="Wohnzimmer",
                manufacturer="MDT",
                model="JAL-0410.02",
                address="1.1.21",
                firmware="2.0",
            ),
            DeviceCreate(
                name="Energiezähler",
                kind="sensor",
                protocol="modbus",
                gateway_id=modbus.id,
                room="Keller",
                manufacturer="Eastron",
                model="SDM630",
                address="unit 1",
                firmware="1.0",
                config={"unit": "kW", "alarm_high": 15.0},
            ),
            DeviceCreate(
                name="Wandpanel Küche",
                kind="viewer",
                protocol="wifi",
                room="Küche",
                manufacturer="Lenovo",
                model="Tab M8",
                address="192.168.1.51",
                firmware="12.4",
                config={"dashboard": "home"},
            ),
            DeviceCreate(
                name="Infodisplay Flur",
                kind="viewer",
                protocol="ethernet",
                room="Flur",
                manufacturer="Raspberry Pi",
                model="Touch Display 2",
                address="192.168.1.52",
                firmware="2026.11",
                config={"dashboard": "weather", "brightness": 50},
            ),
            DeviceCreate(
                name="Heizungssteuerung",
                kind="controller",
                protocol="mqtt",
                room="Keller",
                manufacturer="Shelly",
                model="Pro 4PM",
                address="shellypro4pm-a1b2",
                firmware="1.4.4",
            ),
        ]
        created = [self.create(d, actor) for d in demo]
        with self._db.begin() as conn:
            values = {"Wohnzimmer Klima": 21.4, "Bewegungsmelder Flur": 112.0, "Energiezähler": 2.8}
            for device in created:
                state = dict(_initial_state(device.kind), rssi=self._random.randint(-80, -48))
                if device.name in values:
                    state["value"] = values[device.name]
                if device.name == "Bewegungsmelder Flur":
                    state["battery"] = 18
                if device.name == "Infodisplay Flur":
                    state["unreachable"] = True  # demo: one device offline
                conn.execute(
                    update(devices)
                    .where(devices.c.id == device.id)
                    .values(
                        state=state,
                        last_seen_at=self.now() - timedelta(hours=3) if state.get("unreachable") else self.now(),
                    )
                )
            self._log(conn, None, "System", actor, "seed", "Demo-Geräte angelegt")
        return True

    # -------------------------------------------------------------------------
    # Helpers
    # -------------------------------------------------------------------------
    def _row(self, conn: Connection, device_id: int) -> Row[Any]:
        row = conn.execute(select(devices).where(devices.c.id == device_id)).first()
        if row is None:
            raise not_found("AutomationDevice")
        return row

    def _get(self, conn: Connection, device_id: int) -> AutomationDevice:
        row = self._row(conn, device_id)
        children = conn.execute(select(func.count()).where(devices.c.gateway_id == device_id)).scalar_one()
        return self._to_model(row, children)

    def _check_gateway(
        self, conn: Connection, gateway_id: int | None, kind: str, protocol: str, device_id: int | None
    ) -> None:
        if gateway_id is None:
            if protocol not in GATEWAYLESS_PROTOCOLS and kind != "gateway":
                raise AppError(400, "GATEWAY_REQUIRED", f"{protocol} devices need a gateway")
            return
        if kind == "gateway":
            raise AppError(400, "VALIDATION_ERROR", "A gateway cannot be connected to another gateway")
        if gateway_id == device_id:
            raise AppError(400, "VALIDATION_ERROR", "A device cannot be its own gateway")
        gateway = conn.execute(select(devices.c.kind, devices.c.protocol).where(devices.c.id == gateway_id)).first()
        if gateway is None or gateway.kind != "gateway":
            raise AppError(400, "VALIDATION_ERROR", "gatewayId does not reference a gateway")
        if gateway.protocol != protocol:
            raise AppError(400, "PROTOCOL_MISMATCH", f"Gateway speaks {gateway.protocol}, device {protocol}")

    def _status(self, row: Row[Any]) -> AutomationStatus:
        if not row.enabled:
            return "disabled"
        phase = row.state.get("phase")
        if phase in ("updating", "restarting"):
            return phase  # type: ignore[no-any-return]
        seen = row.last_seen_at
        if seen is None or (self.now() - seen).total_seconds() > OFFLINE_AFTER_SECONDS:
            return "offline"
        return "online"

    def _to_model(self, row: Row[Any], children: int) -> AutomationDevice:
        public = {k: v for k, v in row.state.items() if k in DeviceState.model_fields}
        return AutomationDevice(
            id=row.id,
            name=row.name,
            kind=row.kind,
            protocol=row.protocol,
            gateway_id=row.gateway_id,
            room=row.room,
            manufacturer=row.manufacturer,
            model=row.model,
            address=row.address,
            firmware=row.firmware,
            enabled=row.enabled,
            status=self._status(row),
            config=row.config,
            state=DeviceState(**public),
            last_seen_at=row.last_seen_at,
            created_at=row.created_at,
            updated_at=row.updated_at,
            children=children,
        )

    def _session(self, pairing: _Pairing) -> PairingSession:
        return PairingSession(
            gateway_id=pairing.gateway_id,
            gateway_name=pairing.gateway_name,
            started_at=pairing.started_at,
            expires_at=pairing.expires_at,
            candidates=list(pairing.candidates.values()),
        )

    def _log(
        self,
        conn: Connection,
        device_id: int | None,
        name: str,
        actor: str,
        action: str,
        message: str,
        level: EventLevel = "info",
    ) -> None:
        conn.execute(
            insert(device_events).values(
                device_id=device_id,
                device_name=name,
                at=self.now(),
                actor=actor,
                action=action,
                level=level,
                message=message[:300],
            )
        )

    @staticmethod
    def _prune(conn: Connection) -> None:
        threshold = conn.execute(
            select(device_events.c.id).order_by(device_events.c.id.desc()).offset(MAX_EVENTS).limit(1)
        ).scalar()
        if threshold is not None:
            conn.execute(delete(device_events).where(device_events.c.id <= threshold))


def _initial_state(kind: str) -> dict[str, Any]:
    states: dict[str, dict[str, Any]] = {
        "actuator": {"on": False, "level": 0},
        "controller": {"on": True, "setpoint": 21.0},
        "viewer": {"on": True, "level": 70},
        "sensor": {"value": 20.0},
        "gateway": {},
    }
    return dict(states[kind])


def _address(protocol: str) -> str:
    if protocol in ("zigbee", "thread", "matter"):
        return "0x" + secrets.token_hex(8)
    if protocol == "zwave":
        return f"node {secrets.randbelow(200) + 2}"
    if protocol == "knx":
        return f"1.1.{secrets.randbelow(200) + 30}"
    if protocol == "modbus":
        return f"unit {secrets.randbelow(240) + 2}"
    return ":".join(secrets.token_hex(1) for _ in range(6))


def _bump(version: str) -> str:
    parts = version.split(".")
    if parts and parts[-1].isdigit():
        parts[-1] = str(int(parts[-1]) + 1).zfill(len(parts[-1]))
        return ".".join(parts)
    return (version + ".1") if version else "1.0.1"

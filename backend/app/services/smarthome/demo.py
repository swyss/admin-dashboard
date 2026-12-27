"""Demo devices (SMARTHOME_DEMO_ENABLED): every kind once, commands change the state in memory."""

from __future__ import annotations

from app.core.errors import AppError
from app.models.smarthome import Command, SmartDevice, SmartDeviceState, SmartRoom, SmartScene
from app.services.smarthome.base import Connector, now

ROOMS = {"demo:living": "Wohnzimmer", "demo:kitchen": "Küche", "demo:bedroom": "Schlafzimmer", "demo:hall": "Eingang"}


def _device(id_: str, name: str, room: str, kind: str, caps: list[str], **state: object) -> SmartDevice:
    return SmartDevice(
        id=f"demo:{id_}",
        vendor="demo",
        name=name,
        room=ROOMS[room],
        room_id=room,
        kind=kind,
        model="Demo",
        online=True,
        capabilities=caps,
        state=SmartDeviceState(**state),
        updated_at=now(),
    )


def demo_devices() -> list[SmartDevice]:
    color = ["on", "off", "brightness", "color_temp", "color"]
    return [
        _device(
            "ceiling",
            "Deckenlampe",
            "demo:living",
            "light",
            color,
            on=True,
            brightness=72,
            color_temp=2700,
            color_temp_min=2000,
            color_temp_max=6500,
        ),
        _device(
            "strip",
            "Lightstrip TV",
            "demo:living",
            "light",
            color,
            on=True,
            brightness=40,
            color="#6a3df0",
            color_temp_min=2000,
            color_temp_max=6500,
        ),
        _device("floor", "Stehlampe", "demo:living", "light", ["on", "off", "brightness"], on=False, brightness=60),
        _device(
            "thermostat",
            "Thermostat",
            "demo:living",
            "thermostat",
            ["thermostat_mode", "heat_setpoint", "cool_setpoint"],
            temperature=21.3,
            humidity=44,
            thermostat_mode="heat",
            thermostat_modes=["off", "heat", "cool", "heatcool", "eco"],
            heat_setpoint=21.5,
            cool_setpoint=25.0,
            hvac="heating",
        ),
        _device("blind", "Rollladen", "demo:living", "shade", ["shade_level"], shade_level=65),
        _device(
            "kitchen",
            "Küchenzeile",
            "demo:kitchen",
            "light",
            ["on", "off", "brightness", "color_temp"],
            on=True,
            brightness=100,
            color_temp=4000,
            color_temp_min=2200,
            color_temp_max=6500,
        ),
        _device("coffee", "Kaffeemaschine", "demo:kitchen", "plug", ["on", "off"], on=False, power=0.4, energy=12.8),
        _device("leak", "Wassermelder", "demo:kitchen", "sensor", [], contact="closed", battery=81, temperature=19.8),
        _device(
            "bed",
            "Nachttisch",
            "demo:bedroom",
            "light",
            color,
            on=False,
            brightness=25,
            color_temp=2200,
            color_temp_min=2000,
            color_temp_max=6500,
        ),
        _device(
            "bedroom-sensor", "Klimasensor", "demo:bedroom", "sensor", [], temperature=18.9, humidity=51, battery=64
        ),
        _device("door", "Haustür", "demo:hall", "lock", ["lock", "unlock"], lock="locked", battery=58),
        _device(
            "motion",
            "Bewegungsmelder",
            "demo:hall",
            "sensor",
            [],
            motion=False,
            illuminance=35.0,
            battery=92,
            temperature=19.4,
        ),
        _device("doorbell", "Türklingel", "demo:hall", "doorbell", []),
    ]


class DemoConnector(Connector):
    vendor = "demo"
    auth_mode = "demo"

    def __init__(self, poll_seconds: int) -> None:
        super().__init__(poll_seconds)
        self.account = "Demo"
        self.devices = {d.id: d for d in demo_devices()}
        self.rooms = {
            room_id: SmartRoom(
                id=room_id,
                vendor="demo",
                name=name,
                device_ids=[d.id for d in self.devices.values() if d.room_id == room_id],
            )
            for room_id, name in ROOMS.items()
        }
        self.scenes = {
            s.id: s
            for s in (
                SmartScene(
                    id="demo:relax",
                    vendor="demo",
                    name="Entspannen",
                    room="Wohnzimmer",
                    colors=["#ffb46b", "#ff8a3d", "#c86bfa"],
                ),
                SmartScene(id="demo:read", vendor="demo", name="Lesen", room="Wohnzimmer", colors=["#fff4e0"]),
                SmartScene(id="demo:night", vendor="demo", name="Nachtlicht", room="Schlafzimmer", colors=["#ff7a1a"]),
                SmartScene(id="demo:away", vendor="demo", name="Abwesend", colors=["#3d5afe"]),
            )
        }

    async def refresh(self) -> None:
        return None

    async def execute(self, device: SmartDevice, command: Command) -> None:
        if command.type not in device.capabilities:
            raise AppError(400, "NOT_SUPPORTED", f"{device.name} does not support {command.type}")
        state, value = device.state, command.value
        if command.type in ("on", "off"):
            state.on = command.type == "on"
        elif command.type == "brightness":
            state.brightness = float(value or 0)
            state.on = state.brightness > 0
        elif command.type == "color_temp":
            state.color_temp, state.color, state.on = int(float(value or 0)), None, True
        elif command.type == "color":
            state.color, state.color_temp, state.on = str(value), None, True
        elif command.type == "thermostat_mode":
            state.thermostat_mode = str(value)  # type: ignore[assignment]
            state.hvac = "off" if value == "off" else "idle"
        elif command.type == "heat_setpoint":
            state.heat_setpoint = float(value or 0)
            state.hvac = "heating" if (state.temperature or 0) < state.heat_setpoint else "idle"
        elif command.type == "cool_setpoint":
            state.cool_setpoint = float(value or 0)
        elif command.type in ("lock", "unlock"):
            state.lock = "locked" if command.type == "lock" else "unlocked"
        elif command.type == "shade_level":
            state.shade_level = float(value or 0)
        if device.kind == "plug":
            state.power = 1250.0 if state.on else 0.4
        device.updated_at = now()

    async def activate_scene(self, scene: SmartScene) -> None:
        targets = {"demo:relax": ("#ff8a3d", 45), "demo:read": (None, 100), "demo:night": ("#ff7a1a", 8)}
        if scene.id == "demo:away":
            for device in self.devices.values():
                if device.kind == "light":
                    device.state.on = False
            return
        color, brightness = targets.get(scene.id, (None, 80))
        for device in self.devices.values():
            if device.kind == "light" and device.room == scene.room:
                device.state.on, device.state.brightness = True, brightness
                if color and "color" in device.capabilities:
                    device.state.color, device.state.color_temp = color, None

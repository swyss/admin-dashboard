"""Smart home hub: runs the vendor connectors, merges their caches, routes commands."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import secrets
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

from app.core.errors import AppError, not_found
from app.models.smarthome import (
    Activity,
    Command,
    ConnectorStatus,
    RoomCommand,
    SmartDevice,
    SmartHomeState,
    SmartRoom,
    SmartScene,
    Vendor,
)
from app.services.smarthome.base import Connector, now

logger = logging.getLogger(__name__)

VENDORS: tuple[Vendor, ...] = ("hue", "smartthings", "google")
ACTIVITY_LIMIT = 100
STATE_TTL_SECONDS = 600
MAX_STATES = 20


@dataclass(frozen=True)
class OAuthState:
    vendor: str
    user: str
    redirect_uri: str
    expires: float


class SmartHomeHub:
    def __init__(self, connectors: list[Connector] | None = None) -> None:
        self._connectors: dict[str, Connector] = {}
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._running = False
        self.activity: deque[Activity] = deque(maxlen=ACTIVITY_LIMIT)
        self._states: dict[str, OAuthState] = {}
        # Builds the connectors from the current settings and stored credentials (set by the app)
        self.factory: Callable[[], list[Connector]] | None = None
        self.set_connectors(connectors or [])

    # -- Lifecycle ----------------------------------------------------------------------
    def set_connectors(self, connectors: list[Connector]) -> None:
        """Before start(): replaces the connectors without running tasks."""
        self._connectors = {c.vendor: c for c in connectors}

    @property
    def connectors(self) -> list[Connector]:
        return list(self._connectors.values())

    def connector(self, vendor: str) -> Connector | None:
        return self._connectors.get(vendor)

    async def start(self) -> None:
        self._running = True
        for connector in self._connectors.values():
            self._tasks[connector.vendor] = asyncio.create_task(connector.run(), name=f"smarthome-{connector.vendor}")

    async def stop(self) -> None:
        self._running = False
        tasks = list(self._tasks.values())
        for task in tasks:
            task.cancel()
        for task in tasks:
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task
        self._tasks.clear()
        for connector in self._connectors.values():
            with contextlib.suppress(Exception):
                await connector.close()

    async def reconfigure(self, connectors: list[Connector]) -> None:
        """Live: stops the old connectors and starts the new ones (activity log is kept)."""
        running = self._running
        await self.stop()
        self.set_connectors(connectors)
        if running:
            await self.start()

    async def rebuild(self) -> None:
        """Rebuilds from settings and credentials (after pairing, OAuth or a settings change)."""
        if self.factory is None:
            return
        connectors = await asyncio.to_thread(self.factory)
        await self.reconfigure(connectors)
        # First sync right away so the user sees the result of the connection
        for connector in connectors:
            with contextlib.suppress(Exception):
                await asyncio.wait_for(connector.sync(), timeout=20)

    async def refresh_all(self) -> None:
        for connector in self._connectors.values():
            try:
                await connector.sync()
            except AppError as exc:
                connector._fail("auth_required" if exc.code == "VENDOR_AUTH" else "error", exc.message)

    # -- Read model ---------------------------------------------------------------------
    def statuses(self) -> list[ConnectorStatus]:
        return [c.status() for c in self._connectors.values()]

    def snapshot(self) -> SmartHomeState:
        devices: list[SmartDevice] = []
        rooms: list[SmartRoom] = []
        scenes: list[SmartScene] = []
        for connector in self._connectors.values():
            devices += connector.devices.values()
            rooms += connector.rooms.values()
            scenes += connector.scenes.values()
        return SmartHomeState(
            connectors=self.statuses(),
            devices=sorted(devices, key=lambda d: ((d.room or "~").lower(), d.name.lower())),
            rooms=sorted(rooms, key=lambda r: r.name.lower()),
            scenes=sorted(scenes, key=lambda s: ((s.room or "~").lower(), s.name.lower())),
            activity=list(self.activity),
        )

    def _owner(self, item_id: str) -> Connector:
        vendor = item_id.split(":", 1)[0]
        connector = self._connectors.get(vendor)
        if connector is None:
            raise not_found("Device")
        return connector

    def device(self, device_id: str) -> SmartDevice:
        device = self._owner(device_id).devices.get(device_id)
        if device is None:
            raise not_found("Device")
        return device

    # -- Commands ---------------------------------------------------------------------------
    def log(self, user: str, target: str, action: str, ok: bool, message: str | None = None) -> None:
        self.activity.appendleft(Activity(at=now(), user=user, target=target, action=action, ok=ok, message=message))

    async def _run(self, user: str, target: str, action: str, call: Callable[[], object]) -> None:
        try:
            result = call()
            if asyncio.iscoroutine(result):
                await result
        except AppError as exc:
            self.log(user, target, action, False, exc.message)
            raise
        except Exception as exc:  # network errors of the vendor API
            self.log(user, target, action, False, str(exc)[:200])
            raise AppError(502, "VENDOR_ERROR", f"{target}: {exc}") from exc
        self.log(user, target, action, True)

    @staticmethod
    def _describe(command: Command | RoomCommand) -> str:
        return command.type if command.value is None else f"{command.type} {command.value}"

    async def command(self, device_id: str, command: Command, user: str) -> SmartDevice:
        connector = self._owner(device_id)
        device = self.device(device_id)
        if not device.online:
            raise AppError(409, "DEVICE_OFFLINE", f"{device.name} is offline")
        await self._run(user, device.name, self._describe(command), lambda: connector.execute(device, command))
        return connector.devices.get(device_id, device)

    async def room_command(self, room_id: str, command: RoomCommand, user: str) -> None:
        connector = self._owner(room_id)
        room = connector.rooms.get(room_id)
        if room is None:
            raise not_found("Room")
        await self._run(user, room.name, self._describe(command), lambda: connector.room_command(room, command))

    async def activate_scene(self, scene_id: str, user: str) -> None:
        connector = self._owner(scene_id)
        scene = connector.scenes.get(scene_id)
        if scene is None:
            raise not_found("Scene")
        await self._run(user, scene.name, "scene", lambda: connector.activate_scene(scene))

    # -- OAuth state (CSRF protection of the authorization redirect) --------------------------
    def create_state(self, vendor: str, user: str, redirect_uri: str) -> str:
        current = time.time()
        self._states = {k: v for k, v in self._states.items() if v.expires > current}
        if len(self._states) >= MAX_STATES:
            raise AppError(429, "TOO_MANY_PENDING", "Too many pending authorizations, try again later")
        token = secrets.token_urlsafe(32)
        self._states[token] = OAuthState(vendor, user, redirect_uri, current + STATE_TTL_SECONDS)
        return token

    def consume_state(self, token: str, user: str) -> OAuthState:
        entry = self._states.pop(token, None)
        if entry is None or entry.expires < time.time() or not secrets.compare_digest(entry.user, user):
            raise AppError(400, "OAUTH_STATE", "Authorization expired or started by another user, start again")
        return entry

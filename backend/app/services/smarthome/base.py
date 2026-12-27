"""Connector base: one per vendor, keeps a normalized cache of devices, rooms and scenes."""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import time
from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import httpx
from sqlalchemy import delete, insert, select

from app.core.errors import AppError
from app.models.smarthome import (
    Command,
    ConnectorState,
    ConnectorStatus,
    RoomCommand,
    SmartDevice,
    SmartRoom,
    SmartScene,
    Vendor,
)
from app.services.db import Database, smarthome_credentials
from app.services.settings import SettingsService

logger = logging.getLogger(__name__)

RETRY_BACKOFF_SECONDS = (5, 15, 60, 300)


class VendorError(AppError):
    """The vendor API rejected a request or is unreachable (shown to the user)."""

    def __init__(self, vendor: str, message: str, status_code: int = 502) -> None:
        super().__init__(status_code, "VENDOR_ERROR", f"{vendor}: {message}")


class VendorAuthError(VendorError):
    """Credentials missing, expired or revoked: the connection needs to be set up again."""

    def __init__(self, vendor: str, message: str = "authorization required") -> None:
        super().__init__(vendor, message, status_code=409)
        self.code = "VENDOR_AUTH"


def now() -> datetime:
    return datetime.now(UTC)


def check_response(vendor: str, response: httpx.Response) -> Any:
    """JSON body of a successful response; maps errors without echoing vendor payloads in full."""
    if response.status_code in (401, 403):
        raise VendorAuthError(vendor, f"HTTP {response.status_code}")
    if response.status_code == 429:
        raise VendorError(vendor, "rate limited, try again later", status_code=429)
    if response.status_code >= 400:
        raise VendorError(vendor, f"HTTP {response.status_code}: {response.text[:200]}")
    return response.json() if response.content else None


class Connector(ABC):
    vendor: Vendor
    auth_mode: str | None = None

    def __init__(self, poll_seconds: int) -> None:
        self.poll_seconds = poll_seconds
        self.devices: dict[str, SmartDevice] = {}
        self.rooms: dict[str, SmartRoom] = {}
        self.scenes: dict[str, SmartScene] = {}
        self.state: ConnectorState = "connecting"
        self.message: str | None = None
        self.last_sync: datetime | None = None
        self.account: str | None = None

    # -- To implement ---------------------------------------------------------------
    @abstractmethod
    async def refresh(self) -> None:
        """Reloads devices, rooms and scenes from the vendor."""

    @abstractmethod
    async def execute(self, device: SmartDevice, command: Command) -> None:
        """Sends a command; updates the cache optimistically on success."""

    async def room_command(self, room: SmartRoom, command: RoomCommand) -> None:
        """Default: the command for every light / switch of the room."""
        for device_id in room.device_ids:
            device = self.devices.get(device_id)
            if device is None or command.type not in device.capabilities:
                continue
            await self.execute(device, Command(type=command.type, value=command.value))

    async def activate_scene(self, scene: SmartScene) -> None:
        raise AppError(400, "NOT_SUPPORTED", f"{self.vendor}: scenes are not supported")

    async def close(self) -> None:  # noqa: B027  (optional hook)
        """Releases HTTP clients."""

    def token_expires_at(self) -> datetime | None:
        return None

    # -- Loop ---------------------------------------------------------------------------
    async def run(self) -> None:
        """Polls until cancelled; errors back off and are shown in the status."""
        failures = 0
        while True:
            try:
                await self.sync()
                failures = 0
                await asyncio.sleep(self.poll_seconds)
            except asyncio.CancelledError:
                raise
            except VendorAuthError as exc:
                self._fail("auth_required", exc.message)
                await asyncio.sleep(max(self.poll_seconds, 300))
            except Exception as exc:  # network errors etc.: keep the cache, retry later
                self._fail("error", _short(exc))
                await asyncio.sleep(RETRY_BACKOFF_SECONDS[min(failures, len(RETRY_BACKOFF_SECONDS) - 1)])
                failures += 1

    async def sync(self) -> None:
        await self.refresh()
        self.state = "connected"
        self.message = None
        self.last_sync = now()

    def _fail(self, state: ConnectorState, message: str) -> None:
        if self.state != state or self.message != message:
            logger.warning("Smart home %s: %s", self.vendor, message)
        self.state = state
        self.message = message

    def status(self) -> ConnectorStatus:
        return ConnectorStatus(
            vendor=self.vendor,
            state=self.state,
            message=self.message,
            devices=len(self.devices),
            last_sync=self.last_sync,
            token_expires_at=self.token_expires_at(),
            auth_mode=self.auth_mode,
            account=self.account,
        )


def _short(exc: Exception) -> str:
    text = str(exc) or type(exc).__name__
    return text if len(text) <= 200 else text[:197] + "..."


class Placeholder(Connector):
    """A vendor that is not set up (shown on the connection page)."""

    def __init__(self, vendor: Vendor, state: ConnectorState, message: str | None = None) -> None:
        super().__init__(poll_seconds=3600)
        self.vendor = vendor
        self.state = state
        self.message = message

    async def refresh(self) -> None:
        return None

    async def sync(self) -> None:
        return None  # keeps its state

    async def execute(self, device: SmartDevice, command: Command) -> None:
        raise VendorAuthError(self.vendor)


# -----------------------------------------------------------------------------
# OAuth 2.0 tokens (SmartThings, Google)
# -----------------------------------------------------------------------------
@dataclass
class TokenSet:
    access_token: str
    refresh_token: str
    expires_at: float  # epoch seconds

    def to_dict(self) -> dict[str, Any]:
        return {"access_token": self.access_token, "refresh_token": self.refresh_token, "expires_at": self.expires_at}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TokenSet | None:
        try:
            return cls(str(data["access_token"]), str(data["refresh_token"]), float(data["expires_at"]))
        except (KeyError, TypeError, ValueError):
            return None

    @classmethod
    def from_response(cls, body: dict[str, Any], previous_refresh: str | None = None) -> TokenSet:
        refresh = body.get("refresh_token") or previous_refresh
        if not body.get("access_token") or not refresh:
            raise ValueError("token response without access or refresh token")
        return cls(str(body["access_token"]), str(refresh), time.time() + float(body.get("expires_in", 3600)))


@dataclass(frozen=True)
class OAuthClient:
    vendor: str
    token_url: str
    client_id: str
    client_secret: str
    # "basic": client credentials in the Authorization header (SmartThings), "body": in the form (Google)
    auth_style: str

    async def request(self, http: httpx.AsyncClient, form: dict[str, str]) -> dict[str, Any]:
        data = {**form, "client_id": self.client_id}
        headers = {"Accept": "application/json"}
        if self.auth_style == "basic":
            # HTTP Basic with the client credentials (RFC 6749 2.3.1)
            credentials = base64.b64encode(f"{self.client_id}:{self.client_secret}".encode()).decode()
            headers["Authorization"] = f"Basic {credentials}"
        else:
            data["client_secret"] = self.client_secret
        response = await http.post(self.token_url, data=data, headers=headers)
        if response.status_code in (400, 401):
            # invalid_grant: refresh token revoked / expired
            raise VendorAuthError(self.vendor, "token rejected, connect again")
        body = check_response(self.vendor, response)
        if not isinstance(body, dict):
            raise VendorError(self.vendor, "unexpected token response")
        return body

    async def exchange(self, http: httpx.AsyncClient, code: str, redirect_uri: str) -> TokenSet:
        body = await self.request(
            http, {"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri}
        )
        return TokenSet.from_response(body)

    async def refresh(self, http: httpx.AsyncClient, tokens: TokenSet) -> TokenSet:
        body = await self.request(http, {"grant_type": "refresh_token", "refresh_token": tokens.refresh_token})
        return TokenSet.from_response(body, previous_refresh=tokens.refresh_token)


SaveTokens = Callable[[TokenSet], Awaitable[None]]


class TokenKeeper:
    """Refreshes OAuth tokens before expiry (75 % of the lifetime) and persists rotated tokens at once."""

    REFRESH_MARGIN = 0.25

    def __init__(self, client: OAuthClient, tokens: TokenSet, save: SaveTokens, http: httpx.AsyncClient) -> None:
        self.client = client
        self.tokens = tokens
        self._save = save
        self._http = http
        self._lock = asyncio.Lock()
        self._lifetime = max(60.0, tokens.expires_at - time.time())

    async def access_token(self, force: bool = False) -> str:
        async with self._lock:
            remaining = self.tokens.expires_at - time.time()
            if force or remaining < self._lifetime * self.REFRESH_MARGIN:
                fresh = await self.client.refresh(self._http, self.tokens)
                # Rotated refresh tokens are single use: store before anything else can fail
                await self._save(fresh)
                self._lifetime = max(60.0, fresh.expires_at - time.time())
                self.tokens = fresh
            return self.tokens.access_token


# -----------------------------------------------------------------------------
# Encrypted credential store
# -----------------------------------------------------------------------------
class CredentialStore:
    """JSON documents per vendor, encrypted with the settings key (synchronous: run in a thread)."""

    def __init__(self, db: Database, config: SettingsService) -> None:
        self._db = db
        self._config = config

    @property
    def writable(self) -> bool:
        return self._config.secrets_writable

    def get(self, vendor: str) -> dict[str, Any] | None:
        with self._db.begin() as conn:
            row = conn.execute(select(smarthome_credentials).where(smarthome_credentials.c.vendor == vendor)).first()
        if row is None:
            return None
        plain = self._config.decrypt(row.secret)
        if plain is None:
            logger.warning("Smart home credentials of %s cannot be decrypted (SETTINGS_SECRET_KEY)", vendor)
            return None
        data = json.loads(plain)
        return data if isinstance(data, dict) else None

    def put(self, vendor: str, data: dict[str, Any], actor: str) -> None:
        secret = self._config.encrypt(json.dumps(data))
        with self._db.begin() as conn:
            conn.execute(delete(smarthome_credentials).where(smarthome_credentials.c.vendor == vendor))
            conn.execute(insert(smarthome_credentials).values(vendor=vendor, secret=secret, updated_by=actor))

    def delete(self, vendor: str) -> None:
        with self._db.begin() as conn:
            conn.execute(delete(smarthome_credentials).where(smarthome_credentials.c.vendor == vendor))

    def merge(self, vendor: str, update: dict[str, Any], actor: str) -> None:
        self.put(vendor, {**(self.get(vendor) or {}), **update}, actor)

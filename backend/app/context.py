"""Application service container stored on app.state (explicit dependency injection)."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Annotated

import redis
from fastapi import Depends, Request

from app.core.config import Settings
from app.core.rate_limit import RateLimiter
from app.core.sessions import SessionStore
from app.services.db import Database
from app.services.devices import DeviceService
from app.services.gitrepo.registry import RepoRegistry
from app.services.history import TelemetryHistory
from app.services.network import NetworkMonitor
from app.services.process import ProcessSimulator
from app.services.relationship import RelationshipService
from app.services.settings import SettingsService
from app.services.simulator import Simulator
from app.services.smarthome.base import CredentialStore
from app.services.smarthome.hub import SmartHomeHub
from app.services.system import SystemMonitor
from app.services.users import UserStore

if TYPE_CHECKING:
    from app.services.home.service import HomeService
    from app.services.weather.service import WeatherService


@dataclass
class AppContext:
    settings: Settings
    users: UserStore
    sessions: SessionStore
    login_limiter: RateLimiter
    simulator: Simulator
    home: HomeService
    database: Database
    history: TelemetryHistory
    redis: redis.Redis
    weather: WeatherService | None
    network: NetworkMonitor
    system: SystemMonitor
    devices: DeviceService
    relationship: RelationshipService
    repos: RepoRegistry
    process: ProcessSimulator
    config: SettingsService
    smarthome: SmartHomeHub
    smarthome_credentials: CredentialStore
    # Configuration the services were started with (non-live keys need a restart)
    started_settings: Settings
    config_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    prepared: bool = False  # data stores verified (see app.main.prepare)


def get_context(request: Request) -> AppContext:
    ctx: AppContext = request.app.state.ctx
    return ctx


Ctx = Annotated[AppContext, Depends(get_context)]

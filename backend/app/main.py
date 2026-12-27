"""FastAPI application factory."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import redis
from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from app import __version__, runtime
from app.api import (
    auth,
    dashboard,
    devices,
    home,
    ledger,
    monitoring,
    notes,
    process,
    relationship,
    repos,
    tasks,
    telemetry,
    users,
    weather,
)
from app.api import calendar as calendar_api
from app.api import settings as settings_api
from app.api import smarthome as smarthome_api
from app.context import AppContext
from app.core.config import FrontendMode, Settings
from app.core.errors import DatastoreUnavailableError, register_error_handlers
from app.core.rate_limit import RateLimiter
from app.core.security import SecurityMiddleware
from app.core.sessions import SessionStore
from app.models.auth import Role
from app.models.base import ApiErrorResponse
from app.models.dashboard import ComponentHealth, Health
from app.services.db import Database
from app.services.devices import DeviceService
from app.services.gitrepo.registry import RepoRegistry
from app.services.history import TelemetryHistory, run_recorder
from app.services.home.provider import HomeProvider
from app.services.home.service import HomeService
from app.services.process import ProcessSimulator
from app.services.relationship import RelationshipService
from app.services.settings import SettingsService
from app.services.simulator import Simulator
from app.services.smarthome.base import CredentialStore
from app.services.smarthome.hub import SmartHomeHub
from app.services.smarthome.setup import build_connectors
from app.services.system import SystemMonitor
from app.services.users import UserSeed, UserStore
from app.services.weather.service import WeatherService
from app.wiring import (
    build_history,
    build_network,
    build_process_config,
    build_provider,
    build_repos,
    build_sessions,
    build_weather,
)

API_PREFIX = "/api/v1"
MONITOR_INTERVAL_SECONDS = 5.0
PROCESS_INTERVAL_SECONDS = 1.0
logger = logging.getLogger(__name__)


# -----------------------------------------------------------------------------
# Wiring. Constructors do not connect; `prepare()` verifies all data stores at
# startup (fail fast) and is idempotent.
# -----------------------------------------------------------------------------
def build_context(
    settings: Settings,
    *,
    simulator: Simulator | None = None,
    provider: HomeProvider | None = None,
    database: Database | None = None,
    sessions: SessionStore | None = None,
    history: TelemetryHistory | None = None,
    weather: WeatherService | Literal["default"] | None = "default",
    redis_client: redis.Redis | None = None,
    repos: RepoRegistry | None = None,
) -> AppContext:
    db = database if database is not None else Database(settings.sqlalchemy_url)
    home_provider = provider if provider is not None else build_provider(settings)
    client = (
        redis_client
        if redis_client is not None
        else redis.Redis.from_url(settings.redis_url.get_secret_value(), socket_timeout=3, socket_connect_timeout=3)
    )
    config = SettingsService(db, settings)
    return AppContext(
        settings=settings,
        users=UserStore(
            db,
            [
                UserSeed(settings.admin.username, settings.admin.password, "Administrator", Role.ADMIN),
                UserSeed(settings.viewer.username, settings.viewer.password, "Viewer", Role.VIEWER),
            ],
        ),
        sessions=sessions if sessions is not None else build_sessions(settings),
        login_limiter=RateLimiter(settings.login_rate_limit_per_minute, 60),
        simulator=simulator if simulator is not None else Simulator(),
        home=HomeService(home_provider, db, settings.home_timezone),
        database=db,
        history=history if history is not None else build_history(settings),
        redis=client,
        weather=build_weather(settings) if weather == "default" else weather,
        network=build_network(settings),
        system=SystemMonitor(),
        devices=DeviceService(db),
        relationship=RelationshipService(db, settings.home_timezone),
        repos=repos if repos is not None else build_repos(settings),
        process=ProcessSimulator(build_process_config(settings)),
        config=config,
        smarthome=SmartHomeHub(),
        smarthome_credentials=CredentialStore(db, config),
        started_settings=settings,
    )


def seed_repositories(context: AppContext) -> None:
    """Demo content for the git-backed apps (only into empty repositories)."""
    from app.services.calendar import CalendarService
    from app.services.ledger import LedgerService
    from app.services.notes import NotesService
    from app.services.tasks import TasksService

    for key, make in (
        ("notes", NotesService),
        ("tasks", TasksService),
        ("ledger", lambda repo: LedgerService(repo, context.settings.ledger_currency)),
        ("calendar", lambda repo: CalendarService(repo, context.settings.home_timezone)),
    ):
        repo = next((r for r in context.repos if r.config.key == key), None)
        if repo is None or not repo.available:
            continue
        try:
            if make(repo).seed_demo():
                logger.info("Demo content written to repository %s", key)
        except Exception:  # demo data must never block the start
            logger.exception("Demo content for repository %s failed", key)


async def run_monitors(context: AppContext, interval: float = MONITOR_INTERVAL_SECONDS) -> None:
    """Background sampling: host resources, network, TCP probes, device heartbeat."""
    loop_count = 0
    while True:
        try:
            await run_in_threadpool(context.system.sample)
            await run_in_threadpool(context.network.sample_interfaces)
            await context.network.run_probes()
            if loop_count % 3 == 0:
                await run_in_threadpool(context.devices.tick)
            await context.repos.run_pending()
        except asyncio.CancelledError:
            raise
        except Exception:  # never let a sampling error stop the loop
            logger.exception("Monitor sampling failed")
        loop_count += 1
        await asyncio.sleep(interval)


async def run_process(context: AppContext, interval: float = PROCESS_INTERVAL_SECONDS) -> None:
    """Advances the process simulation in real time (scaled by the time factor)."""
    loop = asyncio.get_running_loop()
    last = loop.time()
    while True:
        await asyncio.sleep(interval)
        now = loop.time()
        try:
            context.process.tick(now - last)
        except Exception:  # never let a simulation error stop the loop
            logger.exception("Process simulation failed")
        last = now


def prepare(context: AppContext) -> None:
    """Checks PostgreSQL, Redis and InfluxDB, creates the schema, seeds demo data.

    Raises DatastoreUnavailableError with a readable message.
    """
    if context.prepared:
        return
    context.database.initialize()
    runtime.load_stored(context)  # overrides from the settings page, before any client is used
    context.repos.initialize()
    store = context.smarthome_credentials
    context.smarthome.factory = lambda: build_connectors(context.settings, store)
    context.smarthome.set_connectors(context.smarthome.factory())
    created = context.users.bootstrap()
    if created:
        logger.info("Created %d initial users from ADMIN_*/VIEWER_* settings", created)
    if not context.sessions.ping():
        raise DatastoreUnavailableError("Redis not reachable (REDIS_URL). Start it via the CLI: Docker > Redis")
    logger.info("Redis ready (sessions)")
    context.history.check()
    logger.info("InfluxDB ready (telemetry history)")
    if context.settings.seed_demo_data:
        context.home.seed_demo_plants()
        context.devices.seed_demo()
        context.relationship.seed_demo()
        seed_repositories(context)
    context.prepared = True


def create_app(settings: Settings, ctx: AppContext | None = None, *, start_simulator: bool = True) -> FastAPI:
    context = ctx if ctx is not None else build_context(settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        await run_in_threadpool(prepare, context)
        tasks: list[asyncio.Task[None]] = []
        if start_simulator:
            context.simulator.start(settings.telemetry_interval_ms / 1000)
            tasks.append(asyncio.create_task(run_recorder(context.simulator.subscribe(), context.history)))
            tasks.append(asyncio.create_task(run_monitors(context)))
            tasks.append(asyncio.create_task(run_process(context)))
            await context.smarthome.start()
        try:
            yield
        finally:
            for task in tasks:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task
            await context.smarthome.stop()
            await context.simulator.stop()
            await context.history.close()
            await context.home.provider.close()
            if context.weather is not None:
                await context.weather.close()
            context.redis.close()
            context.sessions.close()
            context.database.close()

    app = FastAPI(
        title="Modular Admin API",
        version=__version__,
        lifespan=lifespan,
        docs_url=None if settings.is_production else "/api/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/api/openapi.json",
        responses={
            400: {"model": ApiErrorResponse},
            401: {"model": ApiErrorResponse},
            403: {"model": ApiErrorResponse},
        },
    )
    app.state.ctx = context
    register_error_handlers(app)

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Content-Type", "X-Requested-With"],
        )
    app.add_middleware(
        SecurityMiddleware,
        sessions=context.sessions,
        cookie_name=settings.cookie_name,
        limiter=RateLimiter(settings.global_rate_limit_per_minute, 60),
        hsts=settings.secure_cookies,
    )

    api = APIRouter(prefix=API_PREFIX)
    for module in (
        auth,
        users,
        dashboard,
        telemetry,
        home,
        weather,
        monitoring,
        devices,
        relationship,
        repos,
        notes,
        tasks,
        ledger,
        process,
        settings_api,
        smarthome_api,
        calendar_api,
    ):
        api.include_router(module.router)
    app.include_router(api)

    @app.get("/health", response_model=Health, tags=["system"])
    async def health() -> Health:
        """Liveness plus component status (used by the CLI). Contains no secrets."""
        db_ok, sessions_ok, history_ok = await asyncio.gather(
            run_in_threadpool(context.database.ping),
            run_in_threadpool(context.sessions.ping),
            context.history.ping(),
        )
        components = {
            "database": ComponentHealth(backend=context.database.dialect, ok=db_ok),
            "sessions": ComponentHealth(backend="redis", ok=sessions_ok),
            "history": ComponentHealth(backend=context.history.backend, ok=history_ok),
        }
        status = "ok" if all(c.ok for c in components.values()) else "degraded"
        return Health(status=status, version=__version__, components=components)

    if settings.frontend_mode is FrontendMode.STATIC:
        mount_frontend(app, settings.frontend_dist)
    return app


def mount_frontend(app: FastAPI, dist: Path) -> None:
    """Serves the built SPA: hashed assets with long cache, index.html as fallback."""
    index = dist / "index.html"
    if not index.is_file():
        raise RuntimeError(f"Frontend build not found at {dist}. Build it via the CLI: Anwendung > Frontend bauen")
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")
    root_files = {p.name: p for p in dist.iterdir() if p.is_file() and p.name != "index.html"}

    @app.get("/{path:path}", include_in_schema=False, response_model=None)
    async def spa(path: str, request: Request) -> FileResponse | JSONResponse:
        if path.startswith("api/"):
            return JSONResponse({"error": {"code": "NOT_FOUND", "message": "Route not found"}}, status_code=404)
        if path in root_files:  # only known names, no path traversal
            return FileResponse(root_files[path])
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

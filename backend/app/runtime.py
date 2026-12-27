"""Live reconfiguration: applies changed settings to the running services.

Services are replaced as a whole (new client, new configuration). Replaced
clients are closed after a grace period, so requests that still hold the old
instance can finish. Keys marked `live=False` take effect after a restart.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from starlette.concurrency import run_in_threadpool

from app.context import AppContext
from app.core.config import Settings
from app.models.settings import InfrastructureItem, IntegrationStatus, SettingsState, SettingsUpdate
from app.services.gitrepo.git import display_remote
from app.services.settings import REGISTRY
from app.wiring import build_process_config, build_provider, build_weather, network_targets, repo_configs

logger = logging.getLogger(__name__)

CLOSE_GRACE_SECONDS = 30.0
INTEGRATION_TIMEOUT_SECONDS = 5.0

GROUPS: dict[str, tuple[str, ...]] = {
    "homeassistant": ("ha_url", "ha_token", "ha_weather_entity", "ha_timeout_seconds", "home_location_name"),
    "weather": tuple(s.attr for s in REGISTRY if s.section == "weather"),
    "network": ("network_targets", "network_probe_interval_seconds", "network_probe_timeout_seconds"),
    "git": tuple(s.attr for s in REGISTRY if s.section == "git" and s.attr != "ledger_currency"),
    "process": tuple(s.attr for s in REGISTRY if s.section == "process"),
    "smarthome": tuple(s.attr for s in REGISTRY if s.section == "smarthome"),
}


def changed_attrs(old: Settings, new: Settings) -> set[str]:
    return {s.attr for s in REGISTRY if getattr(old, s.attr) != getattr(new, s.attr)}


def _close_later(close: Callable[[], Awaitable[None]], delay: float) -> None:
    async def runner() -> None:
        await asyncio.sleep(delay)
        try:
            await close()
        except Exception:  # closing a replaced client must never fail the app
            logger.exception("Closing a replaced client failed")

    task = asyncio.get_running_loop().create_task(runner())
    _PENDING.add(task)
    task.add_done_callback(_PENDING.discard)


_PENDING: set[asyncio.Task[None]] = set()


def _swap(context: AppContext, new: Settings) -> tuple[set[str], list[Callable[[], Awaitable[None]]], list[str]]:
    """Replaces the affected services. Returns (changed attrs, closers of replaced clients, repos to initialize)."""
    changed = changed_attrs(context.settings, new)
    closers: list[Callable[[], Awaitable[None]]] = []
    repo_keys: list[str] = []

    if changed & set(GROUPS["homeassistant"]):
        closers.append(context.home.provider.close)
        context.home.provider = build_provider(new)
        logger.info("Settings: home provider reconfigured")

    if changed & set(GROUPS["weather"]):
        if context.weather is not None:
            closers.append(context.weather.close)
        context.weather = build_weather(new)
        logger.info("Settings: weather reconfigured")

    if changed & set(GROUPS["network"]):
        context.network.reconfigure(
            network_targets(new), new.network_probe_interval_seconds, new.network_probe_timeout_seconds
        )
        logger.info("Settings: network targets reconfigured")

    if changed & set(GROUPS["git"]):
        repo_keys = context.repos.reconfigure(repo_configs(new), new.git_sync_interval_seconds)
        logger.info("Settings: repositories reconfigured (%s)", ", ".join(repo_keys) or "interval only")

    if changed & set(GROUPS["process"]):
        context.process.configure(build_process_config(new))

    context.settings = new
    return changed, closers, repo_keys


async def apply_settings(context: AppContext, new: Settings, *, grace: float = CLOSE_GRACE_SECONDS) -> set[str]:
    """Applies a new configuration to the running services. Returns the changed attribute names."""
    changed, closers, repo_keys = _swap(context, new)
    if changed & set(GROUPS["smarthome"]):
        await context.smarthome.rebuild()
        logger.info("Settings: smart home connectors rebuilt")
    if repo_keys:
        # Clone / set the new remote in a worker thread (may take a while)
        await run_in_threadpool(context.repos.initialize, repo_keys)
    for close in closers:
        _close_later(close, grace)
    return changed


def load_stored(context: AppContext) -> None:
    """Startup (inside prepare, before the repositories are initialized and any client is used)."""
    service = context.config
    overrides = service.load_overrides()
    if not overrides:
        return
    effective, accepted = service.compose_tolerant(overrides)
    _swap(context, effective)  # replaced clients were never opened: nothing to close
    context.started_settings = effective
    logger.info("Settings: %d stored override(s) applied", len(accepted))


async def update(context: AppContext, body: SettingsUpdate, actor: str) -> set[str]:
    """Validates, stores and applies a change (serialized per process)."""
    service = context.config
    service.check_update(body.values)
    async with context.config_lock:
        overrides = await run_in_threadpool(service.load_overrides)
        for key, value in body.values.items():
            if value is None:
                overrides.pop(key, None)
            else:
                overrides[key] = value
        effective = service.compose(overrides)
        await run_in_threadpool(service.persist, body.values, actor)
        return await apply_settings(context, effective)


# -----------------------------------------------------------------------------
# Read model
# -----------------------------------------------------------------------------
async def integrations(context: AppContext) -> list[IntegrationStatus]:
    settings = context.settings
    result: list[IntegrationStatus] = []

    if settings.home_assistant_enabled:
        try:
            status = await asyncio.wait_for(context.home.provider.status(), INTEGRATION_TIMEOUT_SECONDS)
            state = "ok" if status.connected else "error"
            detail = f"{settings.ha_url} ({status.message or status.location})"
        except TimeoutError:
            state, detail = "error", f"{settings.ha_url} (timeout)"
        result.append(IntegrationStatus(id="homeassistant", state=state, detail=detail))
    else:
        result.append(IntegrationStatus(id="homeassistant", state="off", detail="demo"))

    if context.weather is None:
        result.append(IntegrationStatus(id="weather", state="off", detail="disabled"))
    else:
        providers = context.weather.config.providers
        missing_contact = "met-norway" in providers and not settings.weather_contact
        result.append(
            IntegrationStatus(
                id="weather",
                state="warning" if missing_contact else "ok",
                detail=f"{settings.weather_location_name} ({len(providers)}/5)",
            )
        )

    ok, total = context.network.probe_summary()
    result.append(
        IntegrationStatus(
            id="network",
            state="off" if total == 0 else "ok" if ok == total else "warning" if ok else "error",
            detail=f"{ok}/{total}",
        )
    )

    for repo in context.repos:
        info = repo.status()
        state_map = {"synced": "ok", "local": "off", "ahead": "warning", "behind": "warning", "conflict": "error"}
        result.append(
            IntegrationStatus(
                id=f"git-{repo.config.key}",
                state=state_map.get(info.state, "error"),
                detail=display_remote(repo.config.url),
            )
        )

    smarthome_state = {
        "connected": "ok",
        "connecting": "warning",
        "auth_required": "warning",
        "error": "error",
        "unconfigured": "off",
        "disabled": "off",
    }
    for connector in context.smarthome.statuses():
        if connector.vendor == "demo":
            continue
        result.append(
            IntegrationStatus(
                id=f"smarthome-{connector.vendor}",
                state=smarthome_state.get(connector.state, "off"),
                detail=f"{connector.devices} · {connector.account or connector.message or '-'}",
            )
        )

    process = context.process.snapshot()
    result.append(
        IntegrationStatus(
            id="process",
            state="ok" if process.enabled else "off",
            detail=f"{process.batch.id or '-'} · x{process.time_factor}",
        )
    )
    return result


def _host_of(url: str) -> str:
    """Host, port and path of a connection URL without credentials."""
    rest = url.split("://", 1)[-1]
    return rest.rsplit("@", 1)[-1]


def infrastructure(settings: Settings) -> list[tuple[str, str]]:
    def yes(value: bool) -> str:
        return "true" if value else "false"

    return [
        ("APP_ENV", settings.env.value),
        ("HOST", settings.host),
        ("PORT", str(settings.port)),
        ("FRONTEND_MODE", settings.frontend_mode.value),
        ("SESSION_TTL_MINUTES", str(settings.session_ttl_minutes)),
        ("COOKIE_SECURE", yes(settings.secure_cookies)),
        ("CORS_ORIGINS", ", ".join(settings.cors_origins) or "-"),
        ("LOGIN_RATE_LIMIT_PER_MINUTE", str(settings.login_rate_limit_per_minute)),
        ("DATABASE_URL", _host_of(settings.database_url.get_secret_value())),
        ("REDIS_URL", _host_of(settings.redis_url.get_secret_value())),
        ("INFLUX_URL", settings.influx_url),
        ("INFLUX_BUCKET", f"{settings.influx_org} / {settings.influx_bucket}"),
        ("GIT_REPOS_DIR", str(settings.git_repos_dir)),
        ("GIT_SSH_KEY_PATH", str(settings.git_ssh_key_path) if settings.git_ssh_key_path else "-"),
        ("SETTINGS_SECRET_KEY", "set" if settings.settings_secret_key.get_secret_value() else "-"),
        ("SEED_DEMO_DATA", yes(settings.seed_demo_data)),
    ]


async def state(context: AppContext) -> SettingsState:
    service = context.config
    overrides: dict[str, Any] = await run_in_threadpool(service.load_overrides)
    sections = service.sections(context.settings, overrides, context.started_settings)
    restart = [f.key for s in sections for f in s.fields if f.restart_pending]
    return SettingsState(
        sections=sections,
        infrastructure=[InfrastructureItem(key=k, value=v) for k, v in infrastructure(context.settings)],
        integrations=await integrations(context),
        secrets_writable=service.secrets_writable,
        restart_required=restart,
    )

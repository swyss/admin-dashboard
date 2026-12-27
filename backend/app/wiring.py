"""Construction of the services from the settings (no I/O: constructors do not connect).

Used at startup (app.main.build_context) and for live reconfiguration (app.runtime).
"""

from __future__ import annotations

import logging

import httpx
import redis

from app.core.config import Settings
from app.core.sessions import RedisSessionStore, SessionStore
from app.core.validators import ProbeTarget, parse_target
from app.services.gitrepo.git import RepoConfig
from app.services.gitrepo.registry import RepoRegistry
from app.services.history import InfluxHistory, TelemetryHistory
from app.services.home.demo import DemoProvider
from app.services.home.homeassistant import HomeAssistantProvider
from app.services.home.provider import HomeProvider
from app.services.network import NetworkMonitor
from app.services.process import ProcessConfig
from app.services.weather.cache import RedisResponseCache, ResponseCache
from app.services.weather.service import WeatherConfig, WeatherService

logger = logging.getLogger(__name__)


def build_provider(settings: Settings) -> HomeProvider:
    if settings.home_assistant_enabled:
        assert settings.ha_url is not None and settings.ha_token is not None
        logger.info("Home dashboard: Home Assistant at %s", settings.ha_url)
        return HomeAssistantProvider(
            str(settings.ha_url),
            settings.ha_token.get_secret_value(),
            timezone=settings.home_timezone,
            location=settings.home_location_name,
            weather_entity=settings.ha_weather_entity,
            timeout=settings.ha_timeout_seconds,
        )
    logger.info("Home dashboard: demo data")
    return DemoProvider(settings.home_timezone, settings.home_location_name)


def build_sessions(settings: Settings) -> SessionStore:
    client = redis.Redis.from_url(settings.redis_url.get_secret_value(), socket_timeout=3, socket_connect_timeout=3)
    return RedisSessionStore(client, settings.session_ttl_minutes * 60)


def build_history(settings: Settings) -> TelemetryHistory:
    return InfluxHistory(
        settings.influx_url, settings.influx_token.get_secret_value(), settings.influx_org, settings.influx_bucket
    )


def build_weather(
    settings: Settings,
    cache: ResponseCache | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> WeatherService | None:
    if not settings.weather_enabled:
        logger.info("Weather: disabled")
        return None
    config = WeatherConfig(
        latitude=settings.weather_latitude,
        longitude=settings.weather_longitude,
        location_name=settings.weather_location_name,
        country_code=settings.weather_country,
        language=settings.weather_language,
        contact=settings.weather_contact,
        timeout_seconds=settings.weather_timeout_seconds,
        providers=tuple(settings.weather_providers),
        warning_regions=tuple(settings.weather_warning_regions),
    )
    if not settings.weather_contact and "met-norway" in config.providers:
        logger.info("Weather: MET Norway inactive until WEATHER_CONTACT is set (provider terms)")
    return WeatherService(
        config,
        cache if cache is not None else RedisResponseCache.from_url(settings.redis_url.get_secret_value()),
        transport=transport,
    )


def build_process_config(settings: Settings) -> ProcessConfig:
    return ProcessConfig(
        enabled=settings.process_simulation_enabled,
        time_factor=settings.process_time_factor,
        target_temperature=settings.process_target_temperature,
        hold_seconds=settings.process_hold_seconds,
        fill_level=settings.process_fill_level,
    )


def network_targets(settings: Settings) -> list[ProbeTarget]:
    return [parse_target(t) for t in settings.network_targets]


def build_network(settings: Settings) -> NetworkMonitor:
    return NetworkMonitor(
        network_targets(settings), settings.network_probe_interval_seconds, settings.network_probe_timeout_seconds
    )


def repo_configs(settings: Settings) -> list[RepoConfig]:
    """One dedicated repository per git-backed app."""
    apps = [
        ("notes", "Notizen", settings.notes_repo_url, settings.notes_repo_branch, settings.notes_repo_token),
        ("tasks", "Aufgaben", settings.tasks_repo_url, settings.tasks_repo_branch, settings.tasks_repo_token),
        ("ledger", "Ausgaben", settings.ledger_repo_url, settings.ledger_repo_branch, settings.ledger_repo_token),
        (
            "calendar",
            "Kalender",
            settings.calendar_repo_url,
            settings.calendar_repo_branch,
            settings.calendar_repo_token,
        ),
    ]
    return [
        RepoConfig(
            key=key,
            title=title,
            path=settings.git_repos_dir / key,
            url=url,
            branch=branch,
            token=token.get_secret_value(),
            https_username=settings.git_https_username,
            ssh_key=settings.git_ssh_key_path,
            timeout=settings.git_timeout_seconds,
            allow_local=settings.git_allow_local_remotes,
        )
        for key, title, url, branch, token in apps
    ]


def build_repos(settings: Settings) -> RepoRegistry:
    return RepoRegistry(repo_configs(settings), settings.git_sync_interval_seconds)

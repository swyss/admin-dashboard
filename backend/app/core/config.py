"""Application settings (environment / .env), validated at startup (fail fast)."""

from __future__ import annotations

import secrets
from enum import StrEnum
from functools import cached_property
from pathlib import Path
from typing import Annotated, Literal

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from app.core.validators import parse_target, validate_branch, validate_remote

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
MIN_PASSWORD_LENGTH = 12
POSTGRES_SCHEMES = ("postgresql://", "postgres://", "postgresql+psycopg://")
REDIS_SCHEMES = ("redis://", "rediss://")


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class FrontendMode(StrEnum):
    """How the backend provides the frontend. The Vite dev server is started by the CLI."""

    STATIC = "static"  # serve the built frontend (frontend/app/dist) from FastAPI
    NONE = "none"  # API only (development: Vite proxies /api)


class SeedUser:
    def __init__(self, username: str, password: str, generated: bool) -> None:
        self.username = username
        self.password = password
        self.generated = generated


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra="ignore")

    env: Environment = Field(default=Environment.DEVELOPMENT, alias="APP_ENV")
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    log_level: Literal["critical", "error", "warning", "info", "debug"] = "info"

    # Frontend
    frontend_mode: FrontendMode = FrontendMode.NONE
    frontend_dist: Path = PROJECT_ROOT / "frontend" / "app" / "dist"

    # Sessions & security
    session_ttl_minutes: int = Field(default=480, ge=5, le=24 * 60)
    cookie_secure: bool | None = None
    cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)
    login_rate_limit_per_minute: int = Field(default=10, ge=1, le=1000)
    global_rate_limit_per_minute: int = Field(default=600, ge=10, le=100_000)

    # Key for secrets stored through the settings page (Fernet, derived via HKDF).
    # Empty: tokens can only be configured in .env.
    settings_secret_key: SecretStr = SecretStr("")

    # Seed users
    admin_username: str = Field(default="admin", min_length=1, max_length=64)
    admin_password: SecretStr = SecretStr("")
    viewer_username: str = Field(default="viewer", min_length=1, max_length=64)
    viewer_password: SecretStr = SecretStr("")

    # Simulator
    telemetry_interval_ms: int = Field(default=1000, ge=100, le=60_000)

    # Data stores: all run in dedicated Docker containers (no local engines).
    # PostgreSQL: relational data
    database_url: SecretStr = SecretStr("")
    seed_demo_data: bool = True
    # Redis: sessions
    redis_url: SecretStr = SecretStr("")
    # InfluxDB 2: telemetry history
    influx_url: str = ""
    influx_token: SecretStr = SecretStr("")
    influx_org: str = Field(default="modular-admin", min_length=1)
    influx_bucket: str = Field(default="telemetry", pattern=r"^[A-Za-z0-9_.\-]{1,64}$")

    # Home Assistant (optional; demo data is used when not configured)
    ha_url: AnyHttpUrl | None = None
    ha_token: SecretStr | None = None
    ha_weather_entity: str | None = Field(default=None, pattern=r"^weather\.[a-z0-9_]+$")
    ha_timeout_seconds: float = Field(default=10.0, gt=0, le=60)
    home_timezone: str = "Europe/Zurich"
    home_location_name: str = "Zürich"

    # Weather: free providers without API keys (Open-Meteo, MET Norway, Bright Sky/DWD, MeteoAlarm)
    weather_enabled: bool = True
    weather_latitude: float = Field(default=47.3769, ge=-90, le=90)
    weather_longitude: float = Field(default=8.5417, ge=-180, le=180)
    weather_location_name: str = Field(default="Zürich", min_length=1, max_length=120)
    weather_country: str = Field(default="CH", pattern=r"^[A-Z]{2}$")
    weather_language: Literal["de", "en"] = "de"
    # MET Norway terms require a contact (email or URL) in the User-Agent; empty disables MET Norway
    weather_contact: str = Field(default="", max_length=120, pattern=r"^[^\s\r\n]*$")
    weather_timeout_seconds: float = Field(default=10.0, gt=0, le=30)
    weather_providers: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["open-meteo", "open-meteo-air", "met-norway", "bright-sky", "meteoalarm"]
    )
    # MeteoAlarm areas for the default location (empty: location name)
    weather_warning_regions: Annotated[list[str], NoDecode] = Field(default_factory=list)

    # Git-backed apps (notes, tasks, ledger): one dedicated repository each.
    # Empty URL: local repository only (can be connected later).
    git_repos_dir: Path = PROJECT_ROOT / "data" / "repos"
    git_sync_interval_seconds: int = Field(default=300, ge=0, le=86_400)  # 0 disables background sync
    git_timeout_seconds: int = Field(default=60, ge=5, le=600)
    git_https_username: str = Field(default="x-access-token", max_length=100, pattern=r"^[^\s:]*$")
    git_ssh_key_path: Path | None = None
    # Test/development only: allows file paths as remote (never for production)
    git_allow_local_remotes: bool = False
    notes_repo_url: str = ""
    notes_repo_branch: str = "main"
    notes_repo_token: SecretStr = SecretStr("")
    tasks_repo_url: str = ""
    tasks_repo_branch: str = "main"
    tasks_repo_token: SecretStr = SecretStr("")
    ledger_repo_url: str = ""
    ledger_repo_branch: str = "main"
    ledger_repo_token: SecretStr = SecretStr("")
    calendar_repo_url: str = ""
    calendar_repo_branch: str = "main"
    calendar_repo_token: SecretStr = SecretStr("")
    ledger_currency: str = Field(default="CHF", pattern=r"^[A-Z]{3}$")

    # Network dashboard: TCP probe targets "name=host:port" (configured by the admin only)
    network_targets: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "Cloudflare DNS=1.1.1.1:53",
            "Google DNS=8.8.8.8:53",
            "Open-Meteo=api.open-meteo.com:443",
        ]
    )
    # Smart home: Philips Hue (paired on the connection page), SmartThings, Google Nest (SDM)
    smarthome_poll_seconds: int = Field(default=60, ge=15, le=3600)
    smarthome_demo_enabled: bool = False
    smartthings_token: SecretStr = SecretStr("")
    smartthings_client_id: str = Field(default="", max_length=200)
    smartthings_client_secret: SecretStr = SecretStr("")
    google_sdm_project_id: str = Field(default="", pattern=r"^([0-9a-fA-F-]{36})?$")
    google_client_id: str = Field(default="", max_length=200)
    google_client_secret: SecretStr = SecretStr("")

    # Process dashboard: simulated batch plant
    process_simulation_enabled: bool = True
    process_time_factor: int = Field(default=10, ge=1, le=60)  # simulated seconds per real second
    process_target_temperature: float = Field(default=65.0, ge=30, le=90)
    process_hold_seconds: int = Field(default=120, ge=10, le=3600)
    process_fill_level: float = Field(default=60.0, ge=30, le=90)

    network_probe_interval_seconds: int = Field(default=30, ge=5, le=3600)
    network_probe_timeout_seconds: float = Field(default=2.0, gt=0, le=10)

    @field_validator(
        "ha_url",
        "ha_token",
        "ha_weather_entity",
        mode="before",
    )
    @classmethod
    def _empty_is_none(cls, value: object) -> object:
        # Empty values in .env (e.g. `HA_URL=`) mean "not configured"
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("cors_origins", "weather_providers", "weather_warning_regions", "network_targets", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [o.strip() for o in value.split(",") if o.strip()]
        return value

    @field_validator("weather_providers")
    @classmethod
    def _known_providers(cls, value: list[str]) -> list[str]:
        known = {"open-meteo", "open-meteo-air", "met-norway", "bright-sky", "meteoalarm"}
        unknown = sorted(set(value) - known)
        if unknown:
            raise ValueError(f"Unknown weather providers: {', '.join(unknown)} (known: {', '.join(sorted(known))})")
        return value

    @field_validator("settings_secret_key")
    @classmethod
    def _strong_key(cls, value: SecretStr) -> SecretStr:
        if value.get_secret_value() and len(value.get_secret_value()) < 32:
            raise ValueError("SETTINGS_SECRET_KEY must be at least 32 characters long")
        return value

    @field_validator("git_ssh_key_path", mode="before")
    @classmethod
    def _empty_key(cls, value: object) -> object:
        return None if value in ("", None) else value

    @field_validator("git_repos_dir", "git_ssh_key_path")
    @classmethod
    def _project_relative(cls, value: Path | None) -> Path | None:
        if value is None:
            return None
        return value if value.is_absolute() else (PROJECT_ROOT / value).resolve()

    @field_validator("notes_repo_branch", "tasks_repo_branch", "ledger_repo_branch", "calendar_repo_branch")
    @classmethod
    def _valid_branch(cls, value: str) -> str:
        return validate_branch(value)

    @model_validator(mode="after")
    def _valid_remotes(self) -> Settings:
        for url in (self.notes_repo_url, self.tasks_repo_url, self.ledger_repo_url, self.calendar_repo_url):
            if url:
                validate_remote(url, allow_local=self.git_allow_local_remotes)
        return self

    @field_validator("network_targets")
    @classmethod
    def _valid_targets(cls, value: list[str]) -> list[str]:
        for item in value:
            parse_target(item)
        return value

    @model_validator(mode="after")
    def _validate(self) -> Settings:
        if (self.ha_url is None) != (self.ha_token is None):
            raise ValueError("HA_URL and HA_TOKEN must be set together")
        problems = self._datastore_problems()
        if problems:
            raise ValueError(
                "Data store configuration incomplete: " + "; ".join(problems) + " (create .env via the CLI setup)"
            )
        # Fail fast: resolve seed users (password policy) during validation
        _ = self.admin, self.viewer
        return self

    @property
    def is_production(self) -> bool:
        return self.env is Environment.PRODUCTION

    @property
    def secure_cookies(self) -> bool:
        return True if self.is_production else bool(self.cookie_secure)

    @property
    def cookie_name(self) -> str:
        # __Host- prefix requires Secure, Path=/ and no Domain
        return "__Host-sid" if self.secure_cookies else "sid"

    def _datastore_problems(self) -> list[str]:
        problems = []
        if not self.database_url.get_secret_value().startswith(POSTGRES_SCHEMES):
            problems.append("DATABASE_URL must be a postgresql:// URL")
        if not self.redis_url.get_secret_value().startswith(REDIS_SCHEMES):
            problems.append("REDIS_URL must be a redis:// or rediss:// URL")
        if not self.influx_url.startswith(("http://", "https://")):
            problems.append("INFLUX_URL must be an http(s):// URL")
        if not self.influx_token.get_secret_value():
            problems.append("INFLUX_TOKEN is required")
        return problems

    @property
    def sqlalchemy_url(self) -> str:
        """DATABASE_URL with the psycopg 3 driver."""
        url = self.database_url.get_secret_value()
        for prefix in POSTGRES_SCHEMES:
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix) :]
        return url  # already postgresql+driver://

    @property
    def home_assistant_enabled(self) -> bool:
        return self.ha_url is not None and self.ha_token is not None

    @cached_property
    def admin(self) -> SeedUser:
        return self._seed(self.admin_username, self.admin_password, "ADMIN_PASSWORD")

    @cached_property
    def viewer(self) -> SeedUser:
        return self._seed(self.viewer_username, self.viewer_password, "VIEWER_PASSWORD")

    def _seed(self, username: str, password: SecretStr, name: str) -> SeedUser:
        value = password.get_secret_value()
        if len(value) >= MIN_PASSWORD_LENGTH:
            return SeedUser(username, value, generated=False)
        if value:
            raise ValueError(f"{name} must be at least {MIN_PASSWORD_LENGTH} characters long")
        if self.is_production:
            raise ValueError(f"{name} is required in production")
        return SeedUser(username, secrets.token_urlsafe(12), generated=True)

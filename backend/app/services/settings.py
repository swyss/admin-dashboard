"""Runtime settings: overrides of .env stored in PostgreSQL, plus component defaults.

- The registry below is the whitelist of keys editable through the UI. Data
  stores, ports, cookies, CORS and seed users stay in .env (infrastructure).
- Constraints come from `Settings` itself: every change is validated by
  composing the complete configuration (same validators as at startup).
- Secrets are stored encrypted (Fernet, key derived from SETTINGS_SECRET_KEY
  with HKDF) and never returned by the API.
"""

from __future__ import annotations

import base64
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from annotated_types import Ge, Gt, Le, Lt
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from pydantic import AnyUrl, SecretStr, ValidationError
from sqlalchemy import delete, insert, select

from app.core.config import Settings
from app.core.errors import AppError
from app.models.settings import (
    ComponentDefaults,
    SettingField,
    SettingKind,
    SettingsEvent,
    SettingsSection,
    SettingValue,
)
from app.services.db import Database, app_settings, component_defaults, settings_events

logger = logging.getLogger(__name__)

MAX_COMPONENTS = 150
WEATHER_PROVIDERS = ("open-meteo", "open-meteo-air", "met-norway", "bright-sky", "meteoalarm")


@dataclass(frozen=True)
class Spec:
    attr: str
    section: str
    kind: SettingKind
    live: bool = True
    options: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        return self.attr.upper()


REGISTRY: tuple[Spec, ...] = (
    # Home Assistant
    Spec("ha_url", "homeassistant", "url"),
    Spec("ha_token", "homeassistant", "secret"),
    Spec("ha_weather_entity", "homeassistant", "string"),
    Spec("ha_timeout_seconds", "homeassistant", "float"),
    Spec("home_location_name", "homeassistant", "string"),
    Spec("home_timezone", "homeassistant", "string", live=False),
    # Weather
    Spec("weather_enabled", "weather", "bool"),
    Spec("weather_location_name", "weather", "string"),
    Spec("weather_latitude", "weather", "float"),
    Spec("weather_longitude", "weather", "float"),
    Spec("weather_country", "weather", "string"),
    Spec("weather_language", "weather", "select", options=("de", "en")),
    Spec("weather_contact", "weather", "string"),
    Spec("weather_providers", "weather", "multiselect", options=WEATHER_PROVIDERS),
    Spec("weather_warning_regions", "weather", "list"),
    Spec("weather_timeout_seconds", "weather", "float"),
    # Network
    Spec("network_targets", "network", "list"),
    Spec("network_probe_interval_seconds", "network", "int"),
    Spec("network_probe_timeout_seconds", "network", "float"),
    # Git-backed apps
    Spec("notes_repo_url", "git", "url"),
    Spec("notes_repo_branch", "git", "string"),
    Spec("notes_repo_token", "git", "secret"),
    Spec("tasks_repo_url", "git", "url"),
    Spec("tasks_repo_branch", "git", "string"),
    Spec("tasks_repo_token", "git", "secret"),
    Spec("ledger_repo_url", "git", "url"),
    Spec("ledger_repo_branch", "git", "string"),
    Spec("ledger_repo_token", "git", "secret"),
    Spec("calendar_repo_url", "git", "url"),
    Spec("calendar_repo_branch", "git", "string"),
    Spec("calendar_repo_token", "git", "secret"),
    Spec("git_https_username", "git", "string"),
    Spec("git_sync_interval_seconds", "git", "int"),
    Spec("git_timeout_seconds", "git", "int"),
    Spec("ledger_currency", "git", "string"),
    # Smart home
    Spec("smarthome_demo_enabled", "smarthome", "bool"),
    Spec("smarthome_poll_seconds", "smarthome", "int"),
    Spec("smartthings_token", "smarthome", "secret"),
    Spec("smartthings_client_id", "smarthome", "string"),
    Spec("smartthings_client_secret", "smarthome", "secret"),
    Spec("google_sdm_project_id", "smarthome", "string"),
    Spec("google_client_id", "smarthome", "string"),
    Spec("google_client_secret", "smarthome", "secret"),
    # Process simulation
    Spec("process_simulation_enabled", "process", "bool"),
    Spec("process_time_factor", "process", "int"),
    Spec("process_target_temperature", "process", "float"),
    Spec("process_hold_seconds", "process", "int"),
    Spec("process_fill_level", "process", "float"),
    # Dashboard
    Spec("telemetry_interval_ms", "dashboard", "int", live=False),
)
SPECS = {s.key: s for s in REGISTRY}
SECTIONS = tuple(dict.fromkeys(s.section for s in REGISTRY))


def _fernet(secret: str) -> Fernet:
    key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"modular-admin settings v1").derive(
        secret.encode()
    )
    return Fernet(base64.urlsafe_b64encode(key))


def to_json(value: Any) -> SettingValue | None:
    """Settings attribute -> JSON value for the API."""
    if value is None:
        return None
    if isinstance(value, SecretStr):
        return value.get_secret_value()
    if isinstance(value, AnyUrl | Path):
        return str(value)
    if isinstance(value, list):
        return [str(v) for v in value]
    if isinstance(value, bool | int | float | str):
        return value
    return str(value)


def _bounds(attr: str) -> tuple[float | None, float | None]:
    low = high = None
    for item in Settings.model_fields[attr].metadata:
        if isinstance(item, Ge | Gt):
            low = float(item.ge if isinstance(item, Ge) else item.gt)  # type: ignore[arg-type]
        elif isinstance(item, Le | Lt):
            high = float(item.le if isinstance(item, Le) else item.lt)  # type: ignore[arg-type]
    return low, high


class SettingsService:
    def __init__(self, db: Database, base: Settings) -> None:
        self._db = db
        # Configuration from .env (without UI overrides); the reference for "reset"
        self.base = base
        key = base.settings_secret_key.get_secret_value()
        self._fernet = _fernet(key) if key else None

    @property
    def secrets_writable(self) -> bool:
        return self._fernet is not None

    def encrypt(self, plain: str) -> str:
        if self._fernet is None:
            raise AppError(409, "SECRETS_DISABLED", "SETTINGS_SECRET_KEY is not configured")
        return self._fernet.encrypt(plain.encode()).decode()

    def decrypt(self, token: str) -> str | None:
        """None when no key is configured or the key changed."""
        if self._fernet is None:
            return None
        try:
            return self._fernet.decrypt(token.encode()).decode()
        except InvalidToken:
            return None

    # -- Composition --------------------------------------------------------------
    def compose(self, overrides: dict[str, Any]) -> Settings:
        """Validates the complete configuration (raises AppError 400 with readable details)."""
        data = self.base.model_dump(by_alias=True)
        data.update({SPECS[key].attr: value for key, value in overrides.items()})
        try:
            return Settings.model_validate(data)
        except ValidationError as exc:
            problems = []
            for err in exc.errors():
                where = ".".join(str(p) for p in err["loc"]).upper()
                problems.append(f"{where}: {err['msg']}" if where else str(err["msg"]))
            raise AppError(400, "INVALID_SETTINGS", "; ".join(problems)) from exc

    def compose_tolerant(self, overrides: dict[str, Any]) -> tuple[Settings, dict[str, Any]]:
        """Startup: skips stored overrides that are no longer valid instead of failing."""
        try:
            return self.compose(overrides), overrides
        except AppError:
            accepted: dict[str, Any] = {}
            for key, value in overrides.items():
                try:
                    self.compose({**accepted, key: value})
                    accepted[key] = value
                except AppError as exc:
                    logger.warning("Ignoring stored setting %s: %s", key, exc.message)
            return self.compose(accepted), accepted

    # -- Persistence ----------------------------------------------------------------
    def load_overrides(self) -> dict[str, Any]:
        result: dict[str, Any] = {}
        with self._db.begin() as conn:
            rows = conn.execute(select(app_settings)).all()
        for row in rows:
            spec = SPECS.get(row.key)
            if spec is None:
                continue  # removed in a newer version
            if spec.kind == "secret":
                if self._fernet is None or row.secret is None:
                    logger.warning("Stored secret %s ignored: SETTINGS_SECRET_KEY missing", row.key)
                    continue
                try:
                    result[row.key] = self._fernet.decrypt(row.secret.encode()).decode()
                except InvalidToken:
                    logger.warning("Stored secret %s ignored: SETTINGS_SECRET_KEY changed", row.key)
            else:
                result[row.key] = row.value
        return result

    def check_update(self, values: dict[str, SettingValue | None]) -> None:
        unknown = sorted(set(values) - set(SPECS))
        if unknown:
            raise AppError(400, "UNKNOWN_SETTING", f"Not editable: {', '.join(unknown)}")
        for key, value in values.items():
            if SPECS[key].kind == "secret" and value is not None:
                if not self.secrets_writable:
                    raise AppError(409, "SECRETS_DISABLED", "SETTINGS_SECRET_KEY is not configured")
                if not isinstance(value, str):
                    raise AppError(400, "INVALID_SETTINGS", f"{key}: must be a string")

    def persist(self, values: dict[str, SettingValue | None], actor: str) -> None:
        """Writes the changes and an audit event in one transaction (keys only, no values)."""
        with self._db.begin() as conn:
            for key, value in values.items():
                conn.execute(delete(app_settings).where(app_settings.c.key == key))
                if value is None:
                    continue
                row: dict[str, Any]
                if SPECS[key].kind == "secret":
                    assert self._fernet is not None and isinstance(value, str)
                    row = {"value": None, "secret": self._fernet.encrypt(value.encode()).decode()}
                else:
                    row = {"value": value, "secret": None}
                conn.execute(insert(app_settings).values(key=key, updated_by=actor, **row))
            resets = sorted(k for k, v in values.items() if v is None)
            updates = sorted(k for k, v in values.items() if v is not None)
            for action, keys in (("reset", resets), ("update", updates)):
                if keys:
                    conn.execute(
                        insert(settings_events).values(actor=actor, scope="settings", action=action, keys=keys)
                    )

    # -- Read model -------------------------------------------------------------------
    def sections(self, current: Settings, overrides: dict[str, Any], started: Settings) -> list[SettingsSection]:
        result = []
        for section in SECTIONS:
            fields = []
            for spec in (s for s in REGISTRY if s.section == section):
                value = to_json(getattr(current, spec.attr))
                env_value = to_json(getattr(self.base, spec.attr))
                source: Literal["default", "env", "ui"] = (
                    "ui" if spec.key in overrides else "env" if spec.attr in self.base.model_fields_set else "default"
                )
                low, high = _bounds(spec.attr) if spec.kind in ("int", "float") else (None, None)
                secret = spec.kind == "secret"
                fields.append(
                    SettingField(
                        key=spec.key,
                        section=section,
                        kind=spec.kind,
                        value=None if secret else value,
                        env_value=None if secret else env_value,
                        is_set=bool(value),
                        source=source,
                        live=spec.live,
                        restart_pending=not spec.live and getattr(current, spec.attr) != getattr(started, spec.attr),
                        options=list(spec.options) or None,
                        min=low,
                        max=high,
                    )
                )
            result.append(SettingsSection(id=section, fields=fields))
        return result

    def events(self, limit: int = 50) -> list[SettingsEvent]:
        with self._db.begin() as conn:
            rows = conn.execute(select(settings_events).order_by(settings_events.c.id.desc()).limit(limit)).all()
        return [SettingsEvent.model_validate(row._asdict()) for row in rows]

    # -- Component defaults ------------------------------------------------------------
    def component_defaults(self) -> ComponentDefaults:
        result: dict[str, dict[str, bool | int | float | str]] = {}
        with self._db.begin() as conn:
            for row in conn.execute(select(component_defaults).order_by(component_defaults.c.component)):
                result.setdefault(row.component, {})[row.prop] = row.value
        return ComponentDefaults(result)

    def save_component(self, component: str, values: dict[str, bool | int | float | str], actor: str) -> None:
        with self._db.begin() as conn:
            known = set(conn.execute(select(component_defaults.c.component).distinct()).scalars())
            if values and component not in known and len(known) >= MAX_COMPONENTS:
                raise AppError(409, "LIMIT_REACHED", f"At most {MAX_COMPONENTS} components with defaults")
            conn.execute(delete(component_defaults).where(component_defaults.c.component == component))
            for prop, value in values.items():
                conn.execute(
                    insert(component_defaults).values(component=component, prop=prop, value=value, updated_by=actor)
                )
            conn.execute(
                insert(settings_events).values(
                    actor=actor,
                    scope="components",
                    action="update" if values else "reset",
                    keys=[f"{component}.{p}" for p in sorted(values)] or [component],
                )
            )

    def reset_components(self, actor: str) -> None:
        with self._db.begin() as conn:
            conn.execute(delete(component_defaults))
            conn.execute(insert(settings_events).values(actor=actor, scope="components", action="reset", keys=["*"]))

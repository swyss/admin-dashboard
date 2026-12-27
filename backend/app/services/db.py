"""Relational persistence with SQLAlchemy Core on PostgreSQL (Docker container).

The engine connects lazily; `initialize()` creates the schema at startup.

Schema changes: bump SCHEMA_VERSION and add an idempotent step to `_upgrade`.
For larger evolutions introduce Alembic.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Column,
    Connection,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
    create_engine,
    func,
    select,
)
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import OperationalError

from app.core.errors import DatastoreUnavailableError

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 4
metadata = MetaData()

schema_info = Table("schema_info", metadata, Column("version", Integer, nullable=False))

plants = Table(
    "plants",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("name", String(80), nullable=False),
    Column("species", String(120), nullable=False, server_default=""),
    Column("location", String(80), nullable=False, server_default=""),
    Column("watering_interval_days", Integer, nullable=False),
    Column("fertilize_interval_days", Integer, nullable=False, server_default="30"),
    Column("moisture_min", Integer, nullable=False, server_default="20"),
    Column("moisture_max", Integer, nullable=False, server_default="60"),
    Column("light", String(10), nullable=False, server_default="medium"),
    Column("notes", Text, nullable=False, server_default=""),
    Column("sensor_entity_id", String(110), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    CheckConstraint("watering_interval_days BETWEEN 1 AND 90", name="ck_plants_watering"),
    CheckConstraint("fertilize_interval_days BETWEEN 1 AND 365", name="ck_plants_fertilize"),
    CheckConstraint("moisture_min < moisture_max", name="ck_plants_moisture"),
    CheckConstraint("light IN ('low', 'medium', 'bright', 'direct')", name="ck_plants_light"),
)

care_log = Table(
    "care_log",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("plant_id", Integer, ForeignKey("plants.id", ondelete="CASCADE"), nullable=False),
    Column("action", String(10), nullable=False),
    Column("at", DateTime(timezone=True), nullable=False),
    Column("by", String(64), nullable=False),
    CheckConstraint("action IN ('water', 'fertilize')", name="ck_care_action"),
    Index("ix_care_log_plant_action_at", "plant_id", "action", "at"),
)


# -----------------------------------------------------------------------------
# Users (schema v2): replaces the configuration-only seed users
# -----------------------------------------------------------------------------
users = Table(
    "users",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("username", String(64), nullable=False),
    Column("display_name", String(80), nullable=False),
    Column("role", String(16), nullable=False),
    Column("password_hash", String(200), nullable=False),
    Column("active", Boolean, nullable=False, server_default="true"),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("last_login_at", DateTime(timezone=True), nullable=True),
    CheckConstraint("role IN ('admin', 'controller', 'viewer')", name="ck_users_role"),
)
Index("ux_users_username", func.lower(users.c.username), unique=True)

# -----------------------------------------------------------------------------
# Home automation devices (schema v2)
# -----------------------------------------------------------------------------
DEVICE_KINDS = ("gateway", "controller", "viewer", "sensor", "actuator")
DEVICE_PROTOCOLS = ("zigbee", "zwave", "matter", "thread", "knx", "modbus", "mqtt", "wifi", "bluetooth", "ethernet")

devices = Table(
    "devices",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("name", String(80), nullable=False),
    Column("kind", String(16), nullable=False),
    Column("protocol", String(16), nullable=False),
    Column("gateway_id", Integer, ForeignKey("devices.id", ondelete="SET NULL"), nullable=True),
    Column("room", String(80), nullable=False, server_default=""),
    Column("manufacturer", String(80), nullable=False, server_default=""),
    Column("model", String(80), nullable=False, server_default=""),
    Column("address", String(120), nullable=False, server_default=""),
    Column("firmware", String(40), nullable=False, server_default=""),
    Column("enabled", Boolean, nullable=False, server_default="true"),
    Column("config", JSON, nullable=False),
    Column("state", JSON, nullable=False),
    Column("last_seen_at", DateTime(timezone=True), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    CheckConstraint(f"kind IN {DEVICE_KINDS!r}", name="ck_devices_kind"),
    CheckConstraint(f"protocol IN {DEVICE_PROTOCOLS!r}", name="ck_devices_protocol"),
    CheckConstraint("gateway_id IS NULL OR gateway_id <> id", name="ck_devices_gateway_self"),
    Index("ix_devices_gateway", "gateway_id"),
)

device_events = Table(
    "device_events",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("device_id", Integer, ForeignKey("devices.id", ondelete="SET NULL"), nullable=True),
    Column("device_name", String(80), nullable=False, server_default=""),
    Column("at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("actor", String(64), nullable=False),
    Column("action", String(32), nullable=False),
    Column("level", String(8), nullable=False, server_default="info"),
    Column("message", String(300), nullable=False),
    CheckConstraint("level IN ('info', 'warning', 'error')", name="ck_device_events_level"),
    Index("ix_device_events_at", "at"),
)

# -----------------------------------------------------------------------------
# Relationship (schema v2): one shared space per installation
# -----------------------------------------------------------------------------
rel_profile = Table(
    "rel_profile",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("partner_a", String(60), nullable=False),
    Column("partner_b", String(60), nullable=False),
    Column("together_since", Date, nullable=False),
    Column("currency", String(3), nullable=False, server_default="CHF"),
    CheckConstraint("id = 1", name="ck_rel_profile_single"),
)

rel_dates = Table(
    "rel_dates",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("title", String(80), nullable=False),
    Column("date", Date, nullable=False),
    Column("kind", String(16), nullable=False),
    Column("yearly", Boolean, nullable=False, server_default="true"),
    Column("notes", String(500), nullable=False, server_default=""),
    CheckConstraint("kind IN ('anniversary', 'birthday', 'trip', 'event', 'other')", name="ck_rel_dates_kind"),
)

rel_notes = Table(
    "rel_notes",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("author", String(64), nullable=False),
    Column("text", String(1000), nullable=False),
    Column("color", String(12), nullable=False, server_default="yellow"),
    Column("pinned", Boolean, nullable=False, server_default="false"),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    CheckConstraint("color IN ('yellow', 'blue', 'green', 'pink', 'grey')", name="ck_rel_notes_color"),
)

rel_ideas = Table(
    "rel_ideas",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("title", String(120), nullable=False),
    Column("category", String(16), nullable=False),
    Column("cost", Integer, nullable=False, server_default="1"),
    Column("done", Boolean, nullable=False, server_default="false"),
    Column("done_at", Date, nullable=True),
    Column("created_by", String(64), nullable=False),
    CheckConstraint("category IN ('date', 'trip', 'experience', 'home', 'food')", name="ck_rel_ideas_category"),
    CheckConstraint("cost BETWEEN 0 AND 3", name="ck_rel_ideas_cost"),
)

rel_expenses = Table(
    "rel_expenses",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("title", String(120), nullable=False),
    Column("amount", Numeric(12, 2), nullable=False),
    Column("paid_by", String(1), nullable=False),
    Column("share_a", Integer, nullable=False, server_default="50"),
    Column("date", Date, nullable=False),
    Column("category", String(16), nullable=False, server_default="other"),
    Column("settled", Boolean, nullable=False, server_default="false"),
    CheckConstraint("amount > 0", name="ck_rel_expenses_amount"),
    CheckConstraint("paid_by IN ('a', 'b')", name="ck_rel_expenses_paid_by"),
    CheckConstraint("share_a BETWEEN 0 AND 100", name="ck_rel_expenses_share"),
    Index("ix_rel_expenses_date", "date"),
)

rel_moods = Table(
    "rel_moods",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("partner", String(1), nullable=False),
    Column("date", Date, nullable=False),
    Column("mood", Integer, nullable=False),
    Column("note", String(200), nullable=False, server_default=""),
    CheckConstraint("partner IN ('a', 'b')", name="ck_rel_moods_partner"),
    CheckConstraint("mood BETWEEN 1 AND 5", name="ck_rel_moods_mood"),
    UniqueConstraint("partner", "date", name="ux_rel_moods_partner_date"),
)


# -----------------------------------------------------------------------------
# Runtime settings (schema v3): overrides of .env and component defaults
# -----------------------------------------------------------------------------
app_settings = Table(
    "app_settings",
    metadata,
    Column("key", String(64), primary_key=True),
    # Plain JSON value, or NULL for secrets (then `secret` holds the Fernet token)
    Column("value", JSON, nullable=True),
    Column("secret", Text, nullable=True),
    Column("updated_by", String(64), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)

component_defaults = Table(
    "component_defaults",
    metadata,
    Column("component", String(64), primary_key=True),
    Column("prop", String(64), primary_key=True),
    Column("value", JSON, nullable=False),
    Column("updated_by", String(64), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)

settings_events = Table(
    "settings_events",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("actor", String(64), nullable=False),
    Column("scope", String(16), nullable=False),
    Column("action", String(16), nullable=False),
    # Changed keys only, never values (secrets)
    Column("keys", JSON, nullable=False),
    CheckConstraint("scope IN ('settings', 'components')", name="ck_settings_events_scope"),
    CheckConstraint("action IN ('update', 'reset')", name="ck_settings_events_action"),
    Index("ix_settings_events_at", "at"),
)


# -----------------------------------------------------------------------------
# Smart home (schema v4): credentials of the vendor connections, encrypted
# -----------------------------------------------------------------------------
smarthome_credentials = Table(
    "smarthome_credentials",
    metadata,
    Column("vendor", String(16), primary_key=True),
    # Fernet token of a JSON document (keys, OAuth tokens, pinned certificate)
    Column("secret", Text, nullable=False),
    Column("updated_by", String(64), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    CheckConstraint("vendor IN ('hue', 'smartthings', 'google')", name="ck_smarthome_credentials_vendor"),
)


class DatabaseUnavailableError(DatastoreUnavailableError):
    pass


class Database:
    def __init__(self, url: str) -> None:
        parsed = make_url(url)
        if parsed.get_backend_name() != "postgresql":
            raise ValueError("Only PostgreSQL is supported (DATABASE_URL=postgresql://...)")
        self.dialect = "postgresql"
        self.engine: Engine = create_engine(
            url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=5,
            pool_recycle=1800,
            connect_args={"connect_timeout": 5},
        )
        self._initialized = False

    @property
    def safe_url(self) -> str:
        return self.engine.url.render_as_string(hide_password=True)

    @contextmanager
    def begin(self) -> Iterator[Connection]:
        """Connection inside a transaction (commit on success, rollback on error)."""
        with self.engine.begin() as conn:
            yield conn

    def ping(self) -> bool:
        try:
            with self.engine.connect() as conn:
                conn.execute(select(1))
            return True
        except OperationalError:
            return False

    def initialize(self) -> None:
        """Creates/upgrades the schema (idempotent). Raises DatabaseUnavailableError."""
        if self._initialized:
            return
        try:
            with self.engine.begin() as conn:
                metadata.create_all(conn)
                current = conn.execute(select(schema_info.c.version)).scalar()
                if current is None:
                    conn.execute(schema_info.insert().values(version=SCHEMA_VERSION))
                elif current < SCHEMA_VERSION:
                    self._upgrade(conn, current)
        except OperationalError as exc:
            raise DatabaseUnavailableError(f"Database not reachable ({self.safe_url}): {exc.orig}") from exc
        self._initialized = True
        logger.info("Database ready: %s (schema v%s)", self.safe_url, SCHEMA_VERSION)

    @staticmethod
    def _upgrade(conn: Connection, current: int) -> None:
        # v1 -> v2 -> v3 -> v4: new tables only, already created by create_all()
        logger.info("Database schema upgraded v%s -> v%s", current, SCHEMA_VERSION)
        conn.execute(schema_info.update().values(version=SCHEMA_VERSION))

    def close(self) -> None:
        self.engine.dispose()

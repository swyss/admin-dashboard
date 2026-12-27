"""Backend test fixtures.

PostgreSQL and Redis tests run against the Docker containers (dedicated test
database `<POSTGRES_DB>_test`, Redis DB 15). `python admin.py test` starts the
containers, prepares the test databases and sets:

  TEST_DATABASE_URL=postgresql://user:pw@127.0.0.1:5432/modular_admin_test
  TEST_REDIS_URL=redis://:pw@127.0.0.1:6379/15

InfluxDB is replaced by an HTTP fake (tests/fakes.py); the real container is
covered by tests/test_integration_influx.py when TEST_INFLUX_URL is set.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import redis
from app.context import AppContext
from app.core.config import FrontendMode, Settings
from app.core.sessions import RedisSessionStore
from app.main import build_context, create_app
from app.services.db import Database
from app.services.home.demo import DemoProvider
from app.services.simulator import Simulator
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.fakes import BUCKET, ORG, TOKEN, fake_history

ADMIN = {"username": "admin", "password": "admin-test-password"}
VIEWER = {"username": "viewer", "password": "viewer-test-password"}
XHR = {"X-Requested-With": "XMLHttpRequest"}

HINT = "Backend tests need the Docker data stores. Run them with: python admin.py test"
# Syntactically valid placeholders for tests that never connect
PLACEHOLDER_DB = "postgresql://test:test@127.0.0.1:9/test"
PLACEHOLDER_REDIS = "redis://127.0.0.1:9/15"


def env_url(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        pytest.fail(f"{name} is not set. {HINT}", pytrace=False)
    return value


def make_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "APP_ENV": "test",
        "frontend_mode": FrontendMode.NONE,
        "admin_password": ADMIN["password"],
        "viewer_password": VIEWER["password"],
        "login_rate_limit_per_minute": 100,
        "seed_demo_data": True,
        "database_url": os.environ.get("TEST_DATABASE_URL") or PLACEHOLDER_DB,
        "redis_url": os.environ.get("TEST_REDIS_URL") or PLACEHOLDER_REDIS,
        "influx_url": "http://influx.test:8086",
        "influx_token": TOKEN,
        "influx_org": ORG,
        "influx_bucket": BUCKET,
        # Fresh, private repositories per settings object (never the project's data/)
        "git_repos_dir": Path(tempfile.mkdtemp(prefix="ma-repos-")),
        "git_sync_interval_seconds": 0,
        "_env_file": None,
    }
    values.update(overrides)
    return Settings(**values)


# -----------------------------------------------------------------------------
# Data stores
# -----------------------------------------------------------------------------
def clean_database() -> Database:
    """Test database with the current schema and empty tables."""
    db = Database(make_settings(database_url=env_url("TEST_DATABASE_URL")).sqlalchemy_url)
    db.initialize()
    with db.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE care_log, plants, users, device_events, devices, rel_profile, rel_dates, rel_notes, "
                "rel_ideas, rel_expenses, rel_moods, app_settings, component_defaults, settings_events, "
                "smarthome_credentials "
                "RESTART IDENTITY CASCADE"
            )
        )
    return db


def clean_redis() -> redis.Redis:
    client = redis.Redis.from_url(env_url("TEST_REDIS_URL"))
    client.flushdb()
    return client


def make_context(settings: Settings | None = None, **overrides: Any) -> AppContext:
    settings = settings if settings is not None else make_settings()
    # Defaults are created lazily: an override must not reset (flush) a store
    defaults: dict[str, Any] = {
        "simulator": lambda: Simulator(seed=1, clock=lambda: 1_768_478_400.0),
        "provider": lambda: DemoProvider("Europe/Zurich", "Zürich"),
        "database": clean_database,
        "sessions": lambda: RedisSessionStore(clean_redis(), 3600),
        "history": fake_history,
        # Weather is tested separately with mocked providers (tests/test_weather.py)
        "weather": lambda: None,
    }
    values = {key: overrides[key] if key in overrides else factory() for key, factory in defaults.items()}
    return build_context(settings, **values)


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    settings = make_settings()
    app = create_app(settings, make_context(settings), start_simulator=False)
    with TestClient(app) as c:
        yield c


def login(client: TestClient, user: dict[str, str]) -> dict[str, str]:
    """Logs in and returns headers for subsequent state-changing requests."""
    client.cookies.clear()
    res = client.post("/api/v1/auth/login", json=user, headers=XHR)
    assert res.status_code == 200, res.text
    return XHR

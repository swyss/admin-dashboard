"""Data stores: PostgreSQL (plants), Redis (sessions), InfluxDB client (HTTP fake), health, startup checks."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest
from app.core.errors import DatastoreUnavailableError
from app.core.sessions import RedisSessionStore
from app.main import create_app, prepare
from app.models.auth import Role, User
from app.models.dashboard import Telemetry
from app.services.db import Database, DatabaseUnavailableError
from app.services.history import HistoryUnavailableError, InfluxHistory
from app.services.simulator import Simulator
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.conftest import ADMIN, VIEWER, XHR, clean_redis, login, make_context, make_settings
from tests.fakes import FakeInflux, fake_history

USER = User(username="u", display_name="U", role=Role.VIEWER)


def sample(ts: int, pv: float = 1.0) -> Telemetry:
    return Simulator(seed=1, clock=lambda: ts / 1000).latest().model_copy(update={"ts": ts, "pv_power_kw": pv})


# -----------------------------------------------------------------------------
# PostgreSQL
# -----------------------------------------------------------------------------
def test_plants_on_postgres() -> None:
    ctx = make_context()
    with TestClient(create_app(ctx.settings, ctx, start_simulator=False)) as client:
        login(client, ADMIN)
        assert len(client.get("/api/v1/home/plants").json()) == 5  # seeded once

        body = {
            "name": "Orchidee",
            "wateringIntervalDays": 7,
            "lastWatered": (date.today() - timedelta(days=8)).isoformat(),
        }
        plant = client.post("/api/v1/home/plants", json=body, headers=XHR).json()
        assert plant["health"] == "thirsty"
        watered = client.post(f"/api/v1/home/plants/{plant['id']}/water", headers=XHR).json()
        assert watered["daysUntilWatering"] == 7
        history = client.get(f"/api/v1/home/plants/{plant['id']}/history").json()
        assert history[0]["action"] == "water"
        assert datetime.fromisoformat(history[0]["at"]).tzinfo is not None  # timezone-aware

        # Check constraints are enforced by PostgreSQL as well
        bad = {"name": "X", "wateringIntervalDays": 7, "moistureMin": 70, "moistureMax": 20}
        assert client.post("/api/v1/home/plants", json=bad, headers=XHR).status_code == 400

        assert client.delete(f"/api/v1/home/plants/{plant['id']}", headers=XHR).status_code == 204
        with ctx.database.begin() as conn:  # ON DELETE CASCADE removed the care log
            count = conn.execute(text("SELECT count(*) FROM care_log WHERE plant_id = :id"), {"id": plant["id"]})
            assert count.scalar() == 0


def test_seeding_is_idempotent() -> None:
    ctx = make_context()
    prepare(ctx)
    prepare(ctx)
    assert len(ctx.home.plants.all()) == 5


def test_unreachable_postgres_fails_fast() -> None:
    db = Database("postgresql+psycopg://u:wrong@127.0.0.1:9/db")
    with pytest.raises(DatabaseUnavailableError, match="not reachable") as exc:
        db.initialize()
    assert "wrong" not in str(exc.value)  # password masked
    assert not db.ping()


def test_only_postgres_engine() -> None:
    with pytest.raises(ValueError, match="Only PostgreSQL"):
        Database("sqlite://")


# -----------------------------------------------------------------------------
# Redis sessions
# -----------------------------------------------------------------------------
def test_redis_sessions_roundtrip_and_sliding_ttl() -> None:
    client = clean_redis()
    store = RedisSessionStore(client, ttl_seconds=60)
    session = store.create(USER)
    key = f"session:{session.id}"
    assert 58 <= int(client.ttl(key)) <= 60
    client.expire(key, 5)
    found = store.get(session.id)
    assert found is not None and found.user == USER
    assert int(client.ttl(key)) >= 58  # sliding expiration (reset from 5 s)
    store.destroy(session.id)
    assert store.get(session.id) is None
    assert store.ping()


def test_sessions_survive_backend_restart() -> None:
    settings = make_settings()

    def app() -> TestClient:
        ctx = make_context(settings, sessions=RedisSessionStore(redis_client, 600))
        return TestClient(create_app(settings, ctx, start_simulator=False))

    redis_client = clean_redis()
    with app() as first:
        assert first.post("/api/v1/auth/login", json=VIEWER, headers=XHR).status_code == 200
        cookie = first.cookies.get("sid")
        keys = redis_client.keys("session:*")
        assert len(keys) == 1
    with app() as second:  # "restarted" backend, same Redis
        second.cookies.set("sid", cookie or "")
        assert second.get("/api/v1/auth/me").json()["username"] == "viewer"
        assert second.post("/api/v1/auth/logout", headers=XHR).status_code == 204
    assert redis_client.keys("session:*") == []


def test_redis_outage_returns_503_not_500() -> None:
    import redis

    settings = make_settings()
    down = RedisSessionStore(redis.Redis.from_url("redis://127.0.0.1:9/0", socket_connect_timeout=0.2), 60)
    ctx = make_context(settings, sessions=down)
    app = create_app(settings, ctx, start_simulator=False)
    with pytest.raises(DatastoreUnavailableError, match="Redis not reachable"):
        prepare(ctx)  # startup refuses to run without Redis
    client = TestClient(app)  # not started: only the request path is checked
    client.cookies.set("sid", "x")
    assert client.get("/api/v1/auth/me").status_code == 503
    assert client.post("/api/v1/auth/login", json=VIEWER, headers=XHR).status_code == 503


# -----------------------------------------------------------------------------
# InfluxDB client (HTTP fake)
# -----------------------------------------------------------------------------
async def test_influx_writes_line_protocol_in_batches() -> None:
    fake = FakeInflux()
    history = fake_history(fake)
    for i in range(InfluxHistory.BATCH_SIZE):
        await history.record(sample(1_700_000_000_000 + i))
    assert len(fake.writes) == 1 and history.pending == 0
    first = fake.writes[0].splitlines()[0]
    assert first.startswith("telemetry pv_power_kw=1.0,") and first.endswith(" 1700000000000")
    assert "pump_running=false" in first
    await history.close()


async def test_influx_query_parses_csv() -> None:
    fake = FakeInflux()
    history = fake_history(fake)
    points = await history.query(minutes=60, points=120)
    assert [p.pv_power_kw for p in points] == [4.5, 5.5]
    assert points[1].ts - points[0].ts == 30_000
    assert 'from(bucket: "telemetry")' in fake.queries[0] and "aggregateWindow(every: 30s" in fake.queries[0]
    assert await history.ping()
    await history.close()


async def test_influx_outage_keeps_lines_for_retry_and_query_fails() -> None:
    fake = FakeInflux()
    history = fake_history(fake)
    fake.fail = True
    for i in range(InfluxHistory.BATCH_SIZE):
        await history.record(sample(1_700_000_000_000 + i))
    assert history.pending == InfluxHistory.BATCH_SIZE and not fake.writes
    with pytest.raises(HistoryUnavailableError):
        await history.query(60, 120)
    assert not await history.ping()

    fake.fail = False  # InfluxDB back: the next flush sends the buffered lines
    await history.record(sample(1_700_000_000_100))
    assert history.pending == 0
    assert len(fake.writes[0].splitlines()) == InfluxHistory.BATCH_SIZE + 1
    await history.close()


async def test_influx_retry_buffer_is_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(InfluxHistory, "MAX_PENDING_LINES", 25)
    fake = FakeInflux()
    fake.fail = True
    history = fake_history(fake)
    for i in range(100):
        await history.record(sample(1_700_000_000_000 + i))
    assert history.pending == 25
    await history.close()


def test_influx_startup_check() -> None:
    fake_history().check()
    with pytest.raises(HistoryUnavailableError, match="token"):
        fake_history(token="wrong").check()
    with pytest.raises(HistoryUnavailableError, match="bucket 'missing' not found"):
        fake_history(bucket="missing").check()
    fake = FakeInflux()
    fake.fail = True
    with pytest.raises(HistoryUnavailableError, match="HTTP 503"):
        fake_history(fake).check()
    unreachable = InfluxHistory("http://127.0.0.1:9", "t", "o", "b")
    with pytest.raises(HistoryUnavailableError, match="not reachable"):
        unreachable.check()


# -----------------------------------------------------------------------------
# Health and history endpoint
# -----------------------------------------------------------------------------
def test_health_degraded_and_history_503_when_influx_down() -> None:
    fake = FakeInflux()
    ctx = make_context(history=fake_history(fake))
    with TestClient(create_app(ctx.settings, ctx, start_simulator=False)) as client:
        login(client, VIEWER)
        assert client.get("/api/v1/telemetry/history", params={"minutes": 30, "points": 60}).status_code == 200
        assert client.get("/api/v1/telemetry/history", params={"minutes": 0}).status_code == 400

        fake.fail = True
        body = client.get("/health").json()
        assert body["status"] == "degraded"
        assert body["components"]["history"] == {"backend": "influxdb", "ok": False}
        res = client.get("/api/v1/telemetry/history")
        assert res.status_code == 503 and res.json()["error"]["code"] == "DATASTORE_UNAVAILABLE"

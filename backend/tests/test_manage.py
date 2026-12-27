"""Command line user recovery (python -m app.manage)."""

from __future__ import annotations

import io

import pytest
from app import manage
from app.core.passwords import verify_password
from app.services.db import Database, users
from sqlalchemy import select

from tests.conftest import ADMIN, clean_database, env_url, make_settings


@pytest.fixture
def db(monkeypatch: pytest.MonkeyPatch) -> Database:
    database = clean_database()
    settings = make_settings(database_url=env_url("TEST_DATABASE_URL"), redis_url=env_url("TEST_REDIS_URL"))
    monkeypatch.setattr(manage, "Settings", lambda: settings)
    return database


def run(monkeypatch: pytest.MonkeyPatch, *args: str, stdin: str = "") -> int:
    monkeypatch.setattr("sys.stdin", io.StringIO(stdin))
    return manage.main(list(args))


def test_list_bootstraps_the_seed_admin(
    db: Database, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(monkeypatch, "list") == 0
    assert ADMIN["username"] in capsys.readouterr().out


def test_set_password_creates_and_promotes(db: Database, monkeypatch: pytest.MonkeyPatch) -> None:
    assert run(monkeypatch, "set-password", "rescue", "--admin", stdin="rescue-password-123\n") == 0
    with db.begin() as conn:
        row = conn.execute(select(users).where(users.c.username == "rescue")).one()
    assert row.role == "admin" and row.active and verify_password("rescue-password-123", row.password_hash)


def test_rejects_invalid_input(db: Database, monkeypatch: pytest.MonkeyPatch) -> None:
    assert run(monkeypatch, "set-password", "rescue", stdin="short\n") == 2
    assert run(monkeypatch, "set-password", "bad name", stdin="rescue-password-123\n") == 2


def test_resets_existing_user(db: Database, monkeypatch: pytest.MonkeyPatch) -> None:
    assert run(monkeypatch, "set-password", ADMIN["username"], stdin="another-admin-password\n") == 0
    with db.begin() as conn:
        row = conn.execute(select(users).where(users.c.username == ADMIN["username"])).one()
    assert verify_password("another-admin-password", row.password_hash)

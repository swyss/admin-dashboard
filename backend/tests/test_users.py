"""User management in PostgreSQL: roles, last-admin protection, session revocation."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app.main import create_app
from fastapi.testclient import TestClient

from tests.conftest import ADMIN, VIEWER, XHR, login, make_context, make_settings

NEW = {"username": "carla", "displayName": "Carla", "role": "controller", "password": "carla-secret-pass"}


@pytest.fixture
def fresh() -> Iterator[TestClient]:
    settings = make_settings()
    with TestClient(create_app(settings, make_context(settings), start_simulator=False)) as c:
        yield c


def test_seed_users_bootstrap_the_table(fresh: TestClient) -> None:
    login(fresh, ADMIN)
    users = fresh.get("/api/v1/users").json()
    assert [(u["username"], u["role"]) for u in users] == [("admin", "admin"), ("viewer", "viewer")]
    assert users[0]["lastLoginAt"] is not None
    assert "passwordHash" not in users[0]


def test_only_admins_manage_users(fresh: TestClient) -> None:
    login(fresh, VIEWER)
    assert fresh.get("/api/v1/users").status_code == 403
    assert fresh.post("/api/v1/users", json=NEW, headers=XHR).status_code == 403
    assert fresh.get("/api/v1/users/permissions").status_code == 200


def test_create_login_and_duplicate(fresh: TestClient) -> None:
    login(fresh, ADMIN)
    res = fresh.post("/api/v1/users", json=NEW, headers=XHR)
    assert res.status_code == 201 and res.json()["role"] == "controller"
    assert (
        fresh.post("/api/v1/users", json={**NEW, "username": "CARLA"}, headers=XHR).json()["error"]["code"]
        == "USER_EXISTS"
    )
    me = login(fresh, {"username": "Carla", "password": NEW["password"]})
    assert fresh.get("/api/v1/auth/me", headers=me).json()["role"] == "controller"


def test_password_policy(fresh: TestClient) -> None:
    login(fresh, ADMIN)
    res = fresh.post("/api/v1/users", json={**NEW, "password": "short"}, headers=XHR)
    assert res.status_code == 400


def test_role_change_revokes_sessions(fresh: TestClient) -> None:
    login(fresh, ADMIN)
    fresh.post("/api/v1/users", json=NEW, headers=XHR)
    other = TestClient(fresh.app)
    login(other, {"username": "carla", "password": NEW["password"]})
    assert other.get("/api/v1/auth/me").status_code == 200

    res = fresh.patch("/api/v1/users/carla", json={"role": "viewer"}, headers=XHR)
    assert res.status_code == 200 and res.json()["role"] == "viewer"
    assert other.get("/api/v1/auth/me").status_code == 401  # stale rights revoked

    # Display name only: sessions stay valid
    login(other, {"username": "carla", "password": NEW["password"]})
    fresh.patch("/api/v1/users/carla", json={"displayName": "Carla M."}, headers=XHR)
    assert other.get("/api/v1/auth/me").status_code == 200


def test_deactivated_user_cannot_log_in(fresh: TestClient) -> None:
    login(fresh, ADMIN)
    fresh.patch("/api/v1/users/viewer", json={"active": False}, headers=XHR)
    fresh.cookies.clear()
    res = fresh.post("/api/v1/auth/login", json=VIEWER, headers=XHR)
    assert res.status_code == 401


def test_last_admin_is_protected(fresh: TestClient) -> None:
    login(fresh, ADMIN)
    for patch in ({"role": "viewer"}, {"active": False}):
        res = fresh.patch("/api/v1/users/admin", json=patch, headers=XHR)
        assert res.status_code == 409 and res.json()["error"]["code"] == "LAST_ADMIN"
    assert fresh.delete("/api/v1/users/admin", headers=XHR).json()["error"]["code"] == "SELF_DELETE"
    # With a second admin the first one may be demoted
    fresh.post("/api/v1/users", json={**NEW, "role": "admin"}, headers=XHR)
    assert fresh.patch("/api/v1/users/admin", json={"role": "controller"}, headers=XHR).status_code == 200


def test_delete_user(fresh: TestClient) -> None:
    login(fresh, ADMIN)
    assert fresh.delete("/api/v1/users/viewer", headers=XHR).status_code == 204
    assert fresh.delete("/api/v1/users/viewer", headers=XHR).status_code == 404
    assert fresh.delete("/api/v1/users/bad name", headers=XHR).status_code == 400


def test_change_own_password(fresh: TestClient) -> None:
    login(fresh, VIEWER)
    other = TestClient(fresh.app)
    login(other, VIEWER)
    body = {"currentPassword": "wrong", "newPassword": "viewer-new-password"}
    assert fresh.post("/api/v1/auth/password", json=body, headers=XHR).status_code == 401
    body["currentPassword"] = VIEWER["password"]
    assert fresh.post("/api/v1/auth/password", json=body, headers=XHR).status_code == 204
    assert fresh.get("/api/v1/auth/me").status_code == 200  # new session issued
    assert other.get("/api/v1/auth/me").status_code == 401  # other sessions revoked
    fresh.cookies.clear()
    assert fresh.post("/api/v1/auth/login", json=VIEWER, headers=XHR).status_code == 401
    login(fresh, {"username": "viewer", "password": "viewer-new-password"})

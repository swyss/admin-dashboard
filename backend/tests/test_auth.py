from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import ADMIN, VIEWER, XHR, login


def test_health_has_security_headers(client: TestClient) -> None:
    res = client.get("/health")
    body = res.json()
    assert body["status"] == "ok"
    assert body["components"] == {
        "database": {"backend": "postgresql", "ok": True},
        "sessions": {"backend": "redis", "ok": True},
        "history": {"backend": "influxdb", "ok": True},
    }
    assert res.headers["x-content-type-options"] == "nosniff"
    assert "default-src 'none'" in res.headers["content-security-policy"]


def test_invalid_credentials_are_generic(client: TestClient) -> None:
    for payload in ({"username": "admin", "password": "wrong"}, {"username": "nobody", "password": "x"}):
        res = client.post("/api/v1/auth/login", json=payload, headers=XHR)
        assert res.status_code == 401
        assert res.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_login_validates_input(client: TestClient) -> None:
    res = client.post("/api/v1/auth/login", json={"username": "admin' OR 1=1 --", "password": "x"}, headers=XHR)
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_csrf_header_required_for_writes(client: TestClient) -> None:
    res = client.post("/api/v1/auth/login", json=ADMIN)
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "CSRF_REJECTED"


def test_login_me_logout_cycle(client: TestClient) -> None:
    client.cookies.clear()
    res = client.post("/api/v1/auth/login", json=ADMIN, headers=XHR)
    cookie = res.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert client.get("/api/v1/auth/me").json() == {
        "username": "admin",
        "displayName": "Administrator",
        "role": "admin",
    }
    assert client.post("/api/v1/auth/logout", headers=XHR).status_code == 204
    client.cookies.clear()
    assert client.get("/api/v1/auth/me").status_code == 401


def test_session_rotates_on_login(client: TestClient) -> None:
    login(client, VIEWER)
    first = client.cookies.get("sid")
    client.post("/api/v1/auth/login", json=VIEWER, headers=XHR)
    second = client.cookies.get("sid")
    assert first and second and first != second


def test_unknown_route_uses_error_format(client: TestClient) -> None:
    res = client.get("/api/v1/nope")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "NOT_FOUND"

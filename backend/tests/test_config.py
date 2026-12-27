from __future__ import annotations

import pytest
from pydantic import ValidationError

from tests.conftest import make_settings


def test_generates_dev_passwords_when_empty() -> None:
    settings = make_settings(admin_password="", viewer_password="")
    assert settings.admin.generated and len(settings.admin.password) >= 12


def test_rejects_short_passwords() -> None:
    with pytest.raises(ValueError, match="at least 12"):
        _ = make_settings(admin_password="short").admin


def test_production_requires_passwords_and_secure_cookies() -> None:
    settings = make_settings(APP_ENV="production", frontend_mode="static")
    assert settings.secure_cookies and settings.cookie_name == "__Host-sid"
    with pytest.raises(ValueError, match="required in production"):
        _ = make_settings(APP_ENV="production", frontend_mode="static", admin_password="").admin


def test_home_assistant_needs_url_and_token() -> None:
    with pytest.raises(ValidationError):
        make_settings(ha_url="http://ha.local:8123")
    assert make_settings(ha_url="http://ha.local:8123", ha_token="t").home_assistant_enabled


def test_cors_origins_from_comma_list() -> None:
    assert make_settings(cors_origins="https://a.example, https://b.example").cors_origins == [
        "https://a.example",
        "https://b.example",
    ]


def test_empty_home_assistant_values_mean_disabled() -> None:
    settings = make_settings(ha_url="", ha_token="", ha_weather_entity="")
    assert not settings.home_assistant_enabled


def test_example_env_without_setup_is_rejected() -> None:
    from app.core.config import PROJECT_ROOT, Settings

    # .env.example has no secrets: the backend refuses to start without the CLI setup
    with pytest.raises(ValidationError, match=r"DATABASE_URL.*REDIS_URL.*INFLUX_URL.*INFLUX_TOKEN"):
        Settings(_env_file=PROJECT_ROOT / ".env.example")


def test_postgres_url_uses_psycopg_driver() -> None:
    settings = make_settings(database_url="postgresql://u:p@localhost:5432/db")
    assert settings.sqlalchemy_url == "postgresql+psycopg://u:p@localhost:5432/db"
    assert "p@" not in repr(settings.database_url)  # secret is masked


@pytest.mark.parametrize(
    "override",
    [
        {"database_url": "sqlite:///app.db"},
        {"database_url": "mysql://x"},
        {"database_url": ""},
        {"redis_url": "memory://"},
        {"influx_url": "localhost:8086"},
        {"influx_token": ""},
    ],
)
def test_only_postgres_redis_influx_are_accepted(override: dict[str, str]) -> None:
    with pytest.raises(ValidationError, match="Data store configuration incomplete"):
        make_settings(**override)

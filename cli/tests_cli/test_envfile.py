from __future__ import annotations

import os

import pytest
from admin_cli.datastores import Datastore, ManifestError
from admin_cli.envfile import environment_for_tests, generate_values, mask, read_env, write_env
from admin_cli.paths import ProjectPaths


def test_setup_generates_consistent_urls(project: ProjectPaths, stores: tuple[Datastore, ...]) -> None:
    values, backup = write_env(project.env_example, project.env_file, stores)
    assert backup is None
    env = read_env(project.env_file)
    assert env["POSTGRES_PASSWORD"] and env["POSTGRES_PASSWORD"] in env["DATABASE_URL"]
    assert env["DATABASE_URL"].startswith("postgresql://modular_admin:") and env["DATABASE_URL"].endswith(
        "@127.0.0.1:5432/modular_admin"
    )
    assert env["REDIS_URL"] == f"redis://:{env['REDIS_PASSWORD']}@127.0.0.1:6379/0"
    assert env["INFLUX_URL"] == "http://127.0.0.1:8086" and len(env["INFLUX_TOKEN"]) == 40
    assert len(env["ADMIN_PASSWORD"]) == 16 and values["ADMIN_PASSWORD"] == env["ADMIN_PASSWORD"]
    assert len(env["SETTINGS_SECRET_KEY"]) == 48
    # comments of the template are preserved
    assert "# --- PostgreSQL container" in project.env_file.read_text()
    if os.name != "nt":
        assert project.env_file.stat().st_mode & 0o777 == 0o600


def test_existing_env_is_backed_up(project: ProjectPaths, stores: tuple[Datastore, ...]) -> None:
    project.env_file.write_text("OLD=1\n")
    _, backup = write_env(project.env_example, project.env_file, stores)
    assert backup is not None and backup.read_text() == "OLD=1\n"


def test_setup_keeps_own_settings(project: ProjectPaths, stores: tuple[Datastore, ...]) -> None:
    project.env_file.write_text(
        "HA_URL=http://ha.local:8123\nHA_TOKEN='own token'\nPOSTGRES_PORT=5433\nPOSTGRES_PASSWORD=old\n"
        "LOG_LEVEL=\nMY_EXTRA=1\n"
    )
    values, _ = write_env(project.env_example, project.env_file, stores)
    env = read_env(project.env_file)
    assert env["HA_URL"] == "http://ha.local:8123" and env["HA_TOKEN"] == "own token" and env["MY_EXTRA"] == "1"
    # secrets are renewed, derived values follow the own port
    assert env["POSTGRES_PASSWORD"] == values["POSTGRES_PASSWORD"] != "old"
    assert env["POSTGRES_PORT"] == "5433" and env["DATABASE_URL"].endswith("@127.0.0.1:5433/modular_admin")
    assert env["LOG_LEVEL"] == read_env(project.env_example)["LOG_LEVEL"]


def test_secrets_are_unique_per_call(project: ProjectPaths, stores: tuple[Datastore, ...]) -> None:
    template = read_env(project.env_example)
    a, b = generate_values(stores, template), generate_values(stores, template)
    assert a["POSTGRES_PASSWORD"] != b["POSTGRES_PASSWORD"] and a["INFLUX_TOKEN"] != b["INFLUX_TOKEN"]


def test_derived_values_are_url_encoded(stores: tuple[Datastore, ...]) -> None:
    values = generate_values(stores, {"POSTGRES_USER": "user@x", "POSTGRES_DB": "db", "POSTGRES_PORT": "5433"})
    assert values["DATABASE_URL"].startswith("postgresql://user%40x:") and values["DATABASE_URL"].endswith(
        "@127.0.0.1:5433/db"
    )


def test_missing_template_value_is_reported(stores: tuple[Datastore, ...]) -> None:
    with pytest.raises(ManifestError, match="POSTGRES_USER"):
        generate_values(stores, {"POSTGRES_USER": "", "POSTGRES_DB": "db"})


def test_test_environment_uses_dedicated_test_databases(project: ProjectPaths, stores: tuple[Datastore, ...]) -> None:
    write_env(project.env_example, project.env_file, stores)
    env = read_env(project.env_file)
    test_env = environment_for_tests(stores, env)
    assert test_env["TEST_DATABASE_URL"] == env["DATABASE_URL"] + "_test"
    assert test_env["TEST_REDIS_URL"].endswith("/15") and env["REDIS_URL"].endswith("/0")
    assert test_env["TEST_INFLUX_BUCKET"] == "telemetry_test" != env["INFLUX_BUCKET"]
    assert test_env["TEST_INFLUX_TOKEN"] == env["INFLUX_TOKEN"]


def test_read_env_handles_quotes_and_comments(tmp_path: os.PathLike[str]) -> None:
    from pathlib import Path

    path = Path(tmp_path) / ".env"
    path.write_text("# comment\nA=1\nB='two words'\n  C = \"x\"  \nINVALID LINE\n")
    assert read_env(path) == {"A": "1", "B": "two words", "C": "x"}


def test_mask() -> None:
    assert mask("ADMIN_PASSWORD", "supersecret") == "••••••et"
    assert mask("PORT", "8000") == "8000"
    assert mask("DATABASE_URL", "postgresql://u:pw@h:5432/db") == "postgresql://u:••••••@h:5432/db"
    assert mask("REDIS_URL", "redis://:pw@127.0.0.1:6379/0") == "redis://:••••••@127.0.0.1:6379/0"
    assert mask("ANY_NEW_STORE_URL", "mongodb://u:pw@h/db") == "mongodb://u:••••••@h/db"  # generic
    assert mask("INFLUX_URL", "http://127.0.0.1:8086") == "http://127.0.0.1:8086"

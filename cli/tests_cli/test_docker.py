from __future__ import annotations

import json
import subprocess
from typing import Any

import pytest
from admin_cli.datastores import Datastore
from admin_cli.docker import DockerError, DockerManager
from admin_cli.envfile import write_env
from admin_cli.paths import ProjectPaths

Stores = tuple[Datastore, ...]


class FakeRunner:
    def __init__(self, outputs: dict[str, tuple[int, str, str]] | None = None) -> None:
        self.calls: list[tuple[list[str], dict[str, str] | None]] = []
        self.outputs = outputs or {}

    def __call__(self, cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        self.calls.append((cmd, kwargs.get("env")))
        joined = " ".join(cmd)
        for needle, (code, out, err) in self.outputs.items():
            if needle in joined:
                return subprocess.CompletedProcess(cmd, code, out, err)
        return subprocess.CompletedProcess(cmd, 0, "", "")


@pytest.fixture(autouse=True)
def fake_docker_binary(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("admin_cli.docker.shutil.which", lambda name: f"/usr/bin/{name}")


def test_compose_command_uses_project_file_and_env(project: ProjectPaths, stores: Stores) -> None:
    write_env(project.env_example, project.env_file, stores)
    cmd = DockerManager(project, stores, FakeRunner()).compose_cmd("ps")
    assert cmd[:4] == ["/usr/bin/docker", "compose", "-p", "modular-admin"]
    assert str(project.compose_file) in cmd and str(project.env_file) in cmd and cmd[-1] == "ps"


@pytest.mark.parametrize("as_array", [True, False])
def test_status_parses_both_json_formats(project: ProjectPaths, stores: Stores, as_array: bool) -> None:
    entries = [
        {
            "Service": "postgres",
            "State": "running",
            "Health": "healthy",
            "Name": "modular-admin-postgres-1",
            "Status": "Up 2 minutes (healthy)",
            "Publishers": [{"URL": "127.0.0.1", "PublishedPort": 5432, "TargetPort": 5432}],
        },
        {"Service": "redis", "State": "exited", "Health": "", "Name": "modular-admin-redis-1", "Status": "Exited (0)"},
    ]
    out = json.dumps(entries) if as_array else "\n".join(json.dumps(e) for e in entries)
    status = DockerManager(project, stores, FakeRunner({"ps": (0, out, "")})).status()
    assert status["postgres"].state == "running" and status["postgres"].health == "healthy"
    assert status["postgres"].ports == "127.0.0.1:5432"
    assert status["redis"].state == "exited"
    assert status["influxdb"].state == "missing"


def test_read_only_commands_get_placeholders_without_setup(project: ProjectPaths, stores: Stores) -> None:
    project.env_file.write_text("PORT=8000\n")  # no secrets yet
    runner = FakeRunner()
    manager = DockerManager(project, stores, runner)
    manager.status()
    env = runner.calls[0][1]
    assert env is not None and env["POSTGRES_PASSWORD"] == "unset" and env["INFLUX_TOKEN"] == "unset"
    assert set(manager.missing_secrets()) == {
        "POSTGRES_PASSWORD",
        "REDIS_PASSWORD",
        "INFLUX_ADMIN_PASSWORD",
        "INFLUX_TOKEN",
    }
    with pytest.raises(DockerError, match="Docker-Setup fehlt"):
        manager.up(["postgres"])
    assert len(runner.calls) == 1  # `up` was never executed


def test_up_with_secrets_and_service_validation(project: ProjectPaths, stores: Stores) -> None:
    write_env(project.env_example, project.env_file, stores)
    runner = FakeRunner()
    manager = DockerManager(project, stores, runner)
    manager.up(["postgres", "redis"])
    cmd, env = runner.calls[0]
    assert cmd[-4:] == ["-d", "--remove-orphans", "postgres", "redis"] and env is None
    with pytest.raises(DockerError, match="Unbekannter Container"):
        manager.up(["sqlite"])


def test_errors_are_shortened(project: ProjectPaths, stores: Stores) -> None:
    daemon_down = "Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?"
    manager = DockerManager(project, stores, FakeRunner({"ps": (1, "", daemon_down)}))
    with pytest.raises(DockerError, match=r"^Docker läuft nicht"):
        manager.status()


def test_volumes_listing(project: ProjectPaths, stores: Stores) -> None:
    listing = json.dumps({"Name": "modular-admin_postgres-data", "CreatedAt": "2026-12-19 08:00:00 +0100 CET"})
    df = json.dumps({"Volumes": [{"Name": "modular-admin_postgres-data", "Size": "48.2MB"}]})
    manager = DockerManager(project, stores, FakeRunner({"volume ls": (0, listing, ""), "system df": (0, df, "")}))
    volumes = {v.name: v for v in manager.volumes()}
    assert volumes["modular-admin_postgres-data"].exists and volumes["modular-admin_postgres-data"].size == "48.2MB"
    assert not volumes["modular-admin_redis-data"].exists
    assert len(volumes) == 4


def test_restore_rejects_files_outside_backup_dir(
    project: ProjectPaths, stores: Stores, tmp_path_factory: pytest.TempPathFactory
) -> None:
    outside = tmp_path_factory.mktemp("elsewhere") / "evil.dump"
    outside.write_bytes(b"x")
    manager = DockerManager(project, stores, FakeRunner())
    with pytest.raises(DockerError, match="Ungültige Backup-Datei"):
        manager.restore("postgres", outside)
    with pytest.raises(DockerError, match="keine Backups"):
        manager.backup("redis")
    assert manager.backup_capable() == ["postgres"]


def test_test_reset_runs_manifest_command_in_container(project: ProjectPaths, stores: Stores) -> None:
    write_env(project.env_example, project.env_file, stores)
    runner = FakeRunner()
    manager = DockerManager(project, stores, runner)
    manager.reset_for_tests("redis")
    manager.reset_for_tests("postgres")
    redis_cmd, postgres_cmd = runner.calls[0][0], runner.calls[1][0]
    assert redis_cmd[-7:] == ["exec", "-T", "redis", "redis-cli", "-n", "15", "FLUSHDB"]
    assert postgres_cmd[postgres_cmd.index("exec") :][:3] == ["exec", "-T", "postgres"]
    assert "_test" in postgres_cmd[-1] and "dropdb" in postgres_cmd[-1]  # never the application database


def test_every_datastore_has_dedicated_container_and_localhost_port(stores: Stores) -> None:
    assert [s.key for s in stores] == ["postgres", "redis", "influxdb"]  # only these three for now
    for store in stores:
        text = store.compose_file.read_text()
        assert f"  {store.key}:\n    image:" in text  # exactly this service in its own file
        assert f'"127.0.0.1:${{{store.port_env}' in text  # never bound to 0.0.0.0
        assert "no-new-privileges:true" in text
        for volume in store.volumes:
            assert f"  {volume}:" in text
    root = stores[0].compose_file.parents[2] / "compose.yaml"
    for store in stores:
        assert f"datastores/{store.key}/compose.yaml" in root.read_text()

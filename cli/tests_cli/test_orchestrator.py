from __future__ import annotations

import os
import socket

import pytest
from admin_cli.docker import ContainerStatus, DockerError
from admin_cli.envfile import write_env
from admin_cli.orchestrator import OperationError, Orchestrator
from admin_cli.paths import ProjectPaths
from admin_cli.services import State


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class FakeDocker:
    """In-memory stand-in for DockerManager."""

    def __init__(self, available: bool = True) -> None:
        self.available = available
        self.running: set[str] = set()
        self.calls: list[str] = []
        self.resets: list[str] = []

    def status(self) -> dict[str, ContainerStatus]:
        if not self.available:
            raise DockerError("Docker läuft nicht")
        return {
            s: ContainerStatus(s, "running" if s in self.running else "missing", "healthy" if s in self.running else "")
            for s in ("postgres", "redis", "influxdb")
        }

    def up(self, services: list[str]) -> None:
        self.calls.append(f"up {' '.join(services)}")
        self.running |= set(services)

    def stop(self, services: list[str]) -> None:
        self.calls.append(f"stop {' '.join(services)}")
        self.running -= set(services)

    def restart(self, services: list[str]) -> None:
        self.calls.append(f"restart {' '.join(services)}")

    def reset_for_tests(self, service: str) -> None:
        self.resets.append(service)


TEST_STORES = ("TEST_DATABASE_URL", "TEST_REDIS_URL", "TEST_INFLUX_URL", "TEST_INFLUX_TOKEN", "TEST_INFLUX_ORG")
needs_datastores = pytest.mark.skipif(
    not all(os.environ.get(k) for k in TEST_STORES), reason="TEST_* data stores not set (run via python admin.py test)"
)


@pytest.fixture
def orch(project: ProjectPaths, monkeypatch: pytest.MonkeyPatch) -> tuple[Orchestrator, FakeDocker, list[str]]:
    messages: list[str] = []
    docker = FakeDocker()
    orchestrator = Orchestrator(project, docker=docker, log=lambda level, msg: messages.append(f"{level}: {msg}"))  # type: ignore[arg-type]
    docker.running = set(orchestrator.catalogue.container_keys)  # containers "healthy"
    monkeypatch.setattr("admin_cli.orchestrator.docker_daemon", lambda: (docker.available, "29.0"))
    write_env(project.env_example, project.env_file, orchestrator.datastores)
    # The backend reads the repo .env; environment variables override it for the test process.
    # Data stores: the dedicated test databases (TEST_*) or unreachable placeholders.
    port = free_port()
    monkeypatch.setenv("PORT", str(port))
    project.env_file.write_text(project.env_file.read_text().replace("\nPORT=8000", f"\nPORT={port}"))
    monkeypatch.setenv("SEED_DEMO_DATA", "true")
    monkeypatch.setenv("HA_URL", "")
    monkeypatch.setenv("HA_TOKEN", "")
    mapping = {
        "DATABASE_URL": os.environ.get("TEST_DATABASE_URL", "postgresql://x:x@127.0.0.1:9/x"),
        "REDIS_URL": os.environ.get("TEST_REDIS_URL", "redis://127.0.0.1:9/15"),
        "INFLUX_URL": os.environ.get("TEST_INFLUX_URL", "http://127.0.0.1:9"),
        "INFLUX_TOKEN": os.environ.get("TEST_INFLUX_TOKEN", "x"),
        "INFLUX_ORG": os.environ.get("TEST_INFLUX_ORG", "x"),
        "INFLUX_BUCKET": os.environ.get("TEST_INFLUX_BUCKET", "x"),
    }
    for key, value in mapping.items():
        monkeypatch.setenv(key, value)
    return orchestrator, docker, messages


def test_all_datastores_are_required(project: ProjectPaths) -> None:
    orch = Orchestrator(project, docker=FakeDocker())  # type: ignore[arg-type]
    assert orch.required_containers() == ["postgres", "redis", "influxdb"]


def test_backend_needs_env(project: ProjectPaths) -> None:
    with pytest.raises(OperationError, match=r"\.env fehlt"):
        Orchestrator(project, docker=FakeDocker()).start_backend()  # type: ignore[arg-type]


def test_backend_dependencies_need_docker(project: ProjectPaths) -> None:
    orch = Orchestrator(project, docker=FakeDocker(available=False))  # type: ignore[arg-type]
    write_env(project.env_example, project.env_file, orch.datastores)
    with pytest.raises(OperationError, match="Docker ist nicht verfügbar"):
        orch.start_backend()


def test_backend_starts_missing_containers_first(orch: tuple[Orchestrator, FakeDocker, list[str]]) -> None:
    orchestrator, docker, _ = orch
    docker.running = {"postgres"}
    orchestrator._ensure_dependencies()
    assert docker.calls == ["up redis influxdb"]


def test_start_containers_waits_until_healthy(orch: tuple[Orchestrator, FakeDocker, list[str]]) -> None:
    orchestrator, docker, messages = orch
    orchestrator.start_containers(["postgres", "redis"])
    assert docker.calls == ["up postgres redis"]
    assert any("PostgreSQL bereit" in m for m in messages)


@needs_datastores
def test_real_backend_start_status_stop(orch: tuple[Orchestrator, FakeDocker, list[str]]) -> None:
    orchestrator, _, messages = orch
    orchestrator.start_backend("dev")
    try:
        backend = next(s for s in orchestrator.status() if s.spec.key == "backend")
        assert backend.state is State.RUNNING, backend.detail
        assert "DB postgresql ✓" in backend.detail and "Sessions redis ✓" in backend.detail
        assert "Historie influxdb ✓" in backend.detail
        orchestrator.start_backend("dev")  # idempotent
        assert any("läuft bereits" in m for m in messages)
    finally:
        assert orchestrator.stop_process("backend")
    assert next(s for s in orchestrator.status() if s.spec.key == "backend").state is State.STOPPED


def test_backend_without_reachable_datastores_reports_exit_code(
    orch: tuple[Orchestrator, FakeDocker, list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    orchestrator, _, _ = orch
    monkeypatch.setenv("DATABASE_URL", "postgresql://x:x@127.0.0.1:9/x")  # nothing listens on port 9
    with pytest.raises(OperationError, match="Datenbank-Container nicht erreichbar") as exc:
        orchestrator.start_backend("dev")
    assert "Database not reachable" in str(exc.value)
    assert orchestrator.state.get("backend") is None


def test_backend_crash_reports_exit_code(
    orch: tuple[Orchestrator, FakeDocker, list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    orchestrator, _, _ = orch
    monkeypatch.setenv("ADMIN_PASSWORD", "short")  # invalid -> backend exits with code 2
    with pytest.raises(OperationError, match="Konfigurationsfehler"):
        orchestrator.start_backend("dev")
    assert orchestrator.state.get("backend") is None


def test_port_conflict_is_reported(orch: tuple[Orchestrator, FakeDocker, list[str]]) -> None:
    orchestrator, _, _ = orch
    with socket.socket() as blocker:
        blocker.bind(("127.0.0.1", orchestrator.port("backend")))
        blocker.listen()
        with pytest.raises(OperationError, match="belegt"):
            orchestrator.start_backend("dev")
        status = next(s for s in orchestrator.status() if s.spec.key == "backend")
        assert status.state is State.EXTERNAL


def test_test_databases_are_reset_before_tests(orch: tuple[Orchestrator, FakeDocker, list[str]]) -> None:
    orchestrator, docker, _ = orch
    env = orchestrator.prepare_test_databases()
    assert docker.resets == ["postgres", "redis", "influxdb"]
    assert env["TEST_DATABASE_URL"].endswith("_test") and env["TEST_REDIS_URL"].endswith("/15")


def test_docker_unavailable_status(project: ProjectPaths) -> None:
    orch = Orchestrator(project, docker=FakeDocker(available=False))  # type: ignore[arg-type]
    containers = [s for s in orch.status() if s.spec.key in ("postgres", "redis", "influxdb")]
    assert all(s.state is State.UNAVAILABLE for s in containers)


def test_failing_task_raises(orch: tuple[Orchestrator, FakeDocker, list[str]]) -> None:
    import sys

    orchestrator, _, _ = orch
    lines: list[str] = []
    orchestrator.run_task("ok", [sys.executable, "-c", "print('hello')"], orchestrator.paths.root, lines.append)
    assert "hello" in lines
    with pytest.raises(OperationError, match="Exit-Code 3"):
        orchestrator.run_task(
            "fail", [sys.executable, "-c", "raise SystemExit(3)"], orchestrator.paths.root, lines.append
        )


def test_manage_users_runs_the_backend_tool(
    orch: tuple[Orchestrator, FakeDocker, list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    orchestrator, _, _ = orch
    calls: list[list[str]] = []

    def fake_call(cmd: list[str], cwd: object) -> int:
        calls.append(cmd)
        return 0

    monkeypatch.setattr("admin_cli.orchestrator.subprocess.call", fake_call)
    assert orchestrator.manage_users(["set-password", "admin", "--admin"]) == 0
    # The password is never part of the command line
    assert calls == [[str(orchestrator.paths.python), "-m", "app.manage", "set-password", "admin", "--admin"]]


def test_cli_parses_the_user_command(orch: tuple[Orchestrator, FakeDocker, list[str]]) -> None:
    from admin_cli.cli import build_parser

    args = build_parser(orch[0].catalogue).parse_args(["user", "password", "carla", "--admin"])
    assert (args.command, args.user_command, args.username, args.admin) == ("user", "password", "carla", True)

"""High-level operations: start/stop single services or the whole system."""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Literal

from admin_cli import procs
from admin_cli.checks import docker_daemon, http_json, pnpm_command, port_open
from admin_cli.datastores import load_datastores
from admin_cli.docker import ContainerStatus, DockerError, DockerManager
from admin_cli.envfile import environment_for_tests, read_env
from admin_cli.paths import ProjectPaths
from admin_cli.services import Catalogue, ServiceStatus, State
from admin_cli.state import ProcessRecord, StateStore

from admin_cli.messages import MessageKey, t

LogLevel = Literal["info", "success", "warning", "error"]
Logger = Callable[[LogLevel, str], None]
LineSink = Callable[[str], None]
BackendMode = Literal["dev", "static"]
Profile = Literal["dev", "prod"]
TestSuite = Literal["python", "unit", "e2e"]
TEST_SUITES: tuple[TestSuite, ...] = ("python", "unit", "e2e")

BACKEND_EXIT_CODES = {
    2: MessageKey.CONFIG_ERROR,
    3: MessageKey.DB_CONTAINER_UNREACHABLE,
}


class OperationError(RuntimeError):
    pass


def _noop(_level: LogLevel, _message: str) -> None:
    return None


class Orchestrator:
    BACKEND_TIMEOUT = 60.0
    FRONTEND_TIMEOUT = 45.0
    CONTAINER_TIMEOUT = 180.0

    def __init__(
        self,
        paths: ProjectPaths,
        *,
        state: StateStore | None = None,
        docker: DockerManager | None = None,
        log: Logger = _noop,
    ) -> None:
        self.paths = paths
        self.datastores = load_datastores(paths.datastores_dir)
        self.catalogue = Catalogue(self.datastores)
        self.state = state if state is not None else StateStore(paths.state_file, paths.lock_file)
        self.docker = docker if docker is not None else DockerManager(paths, self.datastores)
        self.log = log

    # -------------------------------------------------------------------------
    # Configuration helpers
    # -------------------------------------------------------------------------
    @property
    def env(self) -> dict[str, str]:
        return read_env(self.paths.env_file)

    def port(self, key: str) -> int:
        spec = self.catalogue[key]
        try:
            return int(self.env.get(spec.port_env) or spec.default_port)
        except ValueError:
            return spec.default_port

    def required_containers(self) -> list[str]:
        """All data store containers (the backend has no local fallback)."""
        return list(self.catalogue.container_keys)

    def backend_url(self) -> str:
        return f"http://127.0.0.1:{self.port('backend')}"

    # -------------------------------------------------------------------------
    # Status
    # -------------------------------------------------------------------------
    def status(self) -> list[ServiceStatus]:
        records = self.state.all()
        backend = self._process_status("backend", records.get("backend"))
        frontend = self._process_status("frontend", records.get("frontend"))
        if frontend.state is State.STOPPED and backend.is_up and records["backend"].meta.get("mode") == "static":
            frontend = ServiceStatus(
                self.catalogue["frontend"], State.SERVED, t(MessageKey.BUILD_SERVED_BY_BACKEND), url=self.backend_url()
            )
        return [backend, frontend, *self._container_statuses()]

    def _process_status(self, key: str, record: ProcessRecord | None) -> ServiceStatus:
        spec = self.catalogue[key]
        port = self.port(key)
        process = procs.process_of(record) if record else None
        if record and process is None:
            self.state.remove(key)  # stale entry (process ended or PID reused)
            record = None
        if record is None:
            if port_open(port):
                return ServiceStatus(spec, State.EXTERNAL, t(MessageKey.PORT_IN_USE_NOT_CLI), port=port)
            return ServiceStatus(spec, State.STOPPED, port=port)

        uptime = time.time() - record.started_at
        url = f"http://127.0.0.1:{port}"
        if key == "backend":
            health = http_json(f"{url}/health")
            mode_label = t(MessageKey.PRODUCTION) if record.meta.get("mode") == "static" else t(MessageKey.DEVELOPMENT)
            if health is None:
                return ServiceStatus(
                    spec, State.STARTING, f"{mode_label} · {t(MessageKey.WAITING_FOR_HEALTH)}", str(record.pid), port, uptime, url
                )
            components = health.get("components", {})
            names = {"database": "DB", "sessions": "Sessions", "history": "Historie"}
            parts = []
            if isinstance(components, dict):
                for name, comp in components.items():
                    if isinstance(comp, dict):
                        parts.append(f"{names.get(name, name)} {comp.get('backend')} {'✓' if comp.get('ok') else '✗'}")
            state = State.RUNNING if health.get("status") == "ok" else State.UNHEALTHY
            return ServiceStatus(spec, state, f"{mode_label} · {' · '.join(parts)}", str(record.pid), port, uptime, url)

        state = State.RUNNING if port_open(port) else State.STARTING
        return ServiceStatus(spec, state, t(MessageKey.HOT_RELOAD_BACKEND), str(record.pid), port, uptime, url)

    def _container_statuses(self) -> list[ServiceStatus]:
        try:
            containers = self.docker.status()
        except DockerError as exc:
            return [
                ServiceStatus(self.catalogue[k], State.UNAVAILABLE, str(exc), port=self.port(k))
                for k in self.catalogue.container_keys
            ]
        return [self._container_status(k, containers[k]) for k in self.catalogue.container_keys]

    def _container_status(self, key: str, c: ContainerStatus) -> ServiceStatus:
        spec = self.catalogue[key]
        port = self.port(key)
        if c.state == "running":
            state = {"healthy": State.RUNNING, "unhealthy": State.UNHEALTHY}.get(c.health, State.STARTING)
            url = f"http://127.0.0.1:{port}" if spec.has_web_ui else ""
            return ServiceStatus(spec, state, c.status, c.name, port, None, url)
        detail = t(MessageKey.NOT_CREATED) if c.state == "missing" else c.status
        return ServiceStatus(spec, State.STOPPED, detail, c.name, port)

    # -------------------------------------------------------------------------
    # Containers
    # -------------------------------------------------------------------------
    def start_containers(self, services: Sequence[str]) -> None:
        services = [s for s in services if s in self.catalogue.container_keys]
        if not services:
            return
        ok, info = docker_daemon()
        if not ok:
            raise OperationError(f"{t(MessageKey.DOCKER_REQUIRED)}: {info}")
        if not self.paths.env_file.is_file():
            raise OperationError(t(MessageKey.ENV_MISSING))
        self.log("info", f"{t(MessageKey.STARTING_CONTAINERS)}: {', '.join(services)}")
        try:
            self.docker.up(services)
        except DockerError as exc:
            raise OperationError(f"{t(MessageKey.CONTAINER_START_FAILED)}: {exc}") from exc
        self._wait_healthy(services)

    def _wait_healthy(self, services: Sequence[str]) -> None:
        deadline = time.monotonic() + self.CONTAINER_TIMEOUT
        pending = set(services)
        while pending:
            status = self.docker.status()
            for svc in list(pending):
                c = status[svc]
                if c.state == "running" and c.health in ("healthy", ""):
                    self.log("success", f"{self.catalogue[svc].label} {t(MessageKey.SERVICE_START)}")
                    pending.discard(svc)
                elif c.health == "unhealthy" or c.state in ("exited", "dead"):
                    raise OperationError(f"{self.catalogue[svc].label} {t(MessageKey.CONTAINER_NOT_STARTING)} ({c.status}). {t(MessageKey.CHECK_LOG)}")
            if pending and time.monotonic() > deadline:
                raise OperationError(f"{t(MessageKey.CONTAINER_START_TIMEOUT)}: {', '.join(sorted(pending))}")
            if pending:
                time.sleep(1.0)

    def stop_containers(self, services: Sequence[str]) -> None:
        services = [s for s in services if s in self.catalogue.container_keys]
        if not services:
            return
        self.log("info", f"{t(MessageKey.STOPPING_CONTAINERS)}: {', '.join(services)}")
        try:
            self.docker.stop(services)
        except DockerError as exc:
            raise OperationError(str(exc)) from exc
        self.log("success", t(MessageKey.CONTAINER_STOPPED))

    # -------------------------------------------------------------------------
    # Backend
    # -------------------------------------------------------------------------
    def start_backend(self, mode: BackendMode = "dev", *, with_dependencies: bool = True) -> None:
        record = self.state.get("backend")
        if record and procs.is_alive(record):
            self.log("info", t(MessageKey.BACKEND_RUNNING))
            return
        if not self.paths.env_file.is_file():
            raise OperationError(t(MessageKey.ENV_MISSING))
        if with_dependencies:
            self._ensure_dependencies()
        port = self.port("backend")
        if port_open(port):
            raise OperationError(f"{t(MessageKey.BACKEND_PORT_IN_USE)}")
        if mode == "static" and not (self.paths.dist_dir / "index.html").is_file():
            self.log("info", t(MessageKey.NO_FRONTEND_BUILD))
            self.build_frontend(lambda line: None)

        cmd = [str(self.paths.python), "-m", "app", "--mode", "static" if mode == "static" else "none"]
        env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"}
        mode_str = t(MessageKey.PRODUCTION) if mode == "static" else t(MessageKey.DEVELOPMENT)
        self.log("info", f"{t(MessageKey.STARTING_BACKEND)} ({mode_str}) auf Port {port}")
        self._spawn("backend", cmd, self.paths.root, env, {"mode": mode, "port": port})
        self._wait_backend(port)

    def _ensure_dependencies(self) -> None:
        needed = self.required_containers()
        try:
            running = {
                k for k, c in self.docker.status().items() if c.state == "running" and c.health in ("healthy", "")
            }
        except DockerError as exc:
            raise OperationError(
                f"{t(MessageKey.CONTAINER_UNREACHABLE)}: {exc}"
            ) from exc
        missing = [s for s in needed if s not in running]
        if missing:
            self.log("info", f"{t(MessageKey.DEPENDENCIES_STARTING)}: {', '.join(missing)}")
            self.start_containers(missing)

    def _wait_backend(self, port: int) -> None:
        deadline = time.monotonic() + self.BACKEND_TIMEOUT
        while time.monotonic() < deadline:
            record = self.state.get("backend")
            process = procs.process_of(record) if record else None
            if process is None:
                self.state.remove("backend")
                raise OperationError(self._crash_message("backend", procs.exit_code(record.pid) if record else None))
            health = http_json(f"http://127.0.0.1:{port}/health")
            if health is not None:
                level: LogLevel = "success" if health.get("status") == "ok" else "warning"
                self.log(level, f"{t(MessageKey.BACKEND_READY)} ({health.get('status')}) → http://127.0.0.1:{port}")
                return
            time.sleep(0.5)
        raise OperationError(t(MessageKey.BACKEND_NOT_RESPONDING))

    def _crash_message(self, key: str, code: int | None = None) -> str:
        lines = procs.tail(self.paths.log_file(key), 15)
        reason = BACKEND_EXIT_CODES.get(code, f"Exit-Code {code}") if code is not None else ""
        relevant = [ln for ln in lines if ln.strip() and not ln.startswith("===")][-4:]
        return f"{self.catalogue[key].label} beendet sich beim Start. {reason}\n" + "\n".join(relevant)

    # -------------------------------------------------------------------------
    # Frontend
    # -------------------------------------------------------------------------
    def start_frontend(self) -> None:
        record = self.state.get("frontend")
        if record and procs.is_alive(record):
            self.log("info", t(MessageKey.FRONTEND_RUNNING))
            return
        node = shutil.which("node")
        if node is None:
            raise OperationError(t(MessageKey.NODE_NOT_FOUND))
        if not self.paths.vite_js.is_file():
            raise OperationError(t(MessageKey.FRONTEND_DEPENDENCIES_MISSING))
        port = self.port("frontend")
        if port_open(port):
            raise OperationError(t(MessageKey.FRONTEND_PORT_IN_USE))
        if not port_open(self.port("backend")):
            self.log("warning", t(MessageKey.BACKEND_NOT_RUNNING))

        cmd = [node, str(self.paths.vite_js), "--host", "127.0.0.1", "--port", str(port), "--strictPort"]
        env = {**os.environ, "BACKEND_URL": self.backend_url(), "FORCE_COLOR": "0"}
        self.log("info", f"{t(MessageKey.STARTING_FRONTEND)} {port}")
        self._spawn("frontend", cmd, self.paths.shell_dir, env, {"port": port})

        deadline = time.monotonic() + self.FRONTEND_TIMEOUT
        while time.monotonic() < deadline:
            record = self.state.get("frontend")
            if record is None or not procs.is_alive(record):
                self.state.remove("frontend")
                raise OperationError(self._crash_message("frontend", procs.exit_code(record.pid) if record else None))
            if port_open(port):
                self.log("success", f"{t(MessageKey.FRONTEND_READY)} → http://127.0.0.1:{port}")
                return
            time.sleep(0.5)
        raise OperationError(t(MessageKey.FRONTEND_NOT_RESPONDING))

    # -------------------------------------------------------------------------
    # Generic
    # -------------------------------------------------------------------------
    def _spawn(self, key: str, cmd: list[str], cwd: Path, env: dict[str, str], meta: dict[str, object]) -> None:
        log_path = self.paths.log_file(key)
        spawned = procs.spawn_detached(cmd, cwd, env, log_path)
        self.state.put(
            ProcessRecord(
                name=key,
                pid=spawned.pid,
                create_time=spawned.create_time,
                cmd=cmd,
                cwd=str(cwd),
                log=str(log_path),
                started_at=time.time(),
                meta=meta,
            )
        )

    def stop_process(self, key: str) -> bool:
        record = self.state.get(key)
        if record is None:
            self.log("info", f"{self.catalogue[key].label} {t(MessageKey.SERVICE_NOT_RUNNING)}")
            return False
        self.log("info", f"{t(MessageKey.STOPPING_SERVICE)} {self.catalogue[key].label} (PID {record.pid})")
        stopped = procs.stop_tree(record)
        self.state.remove(key)
        if stopped:
            self.log("success", f"{self.catalogue[key].label} {t(MessageKey.SERVICE_STOPPED)}")
        return stopped

    def start(self, key: str, *, backend_mode: BackendMode = "dev") -> None:
        if key == "backend":
            self.start_backend(backend_mode)
        elif key == "frontend":
            self.start_frontend()
        else:
            self.start_containers([key])

    def stop(self, key: str) -> None:
        if key in self.catalogue.container_keys:
            self.stop_containers([key])
        else:
            self.stop_process(key)

    def restart(self, key: str) -> None:
        mode: BackendMode = "dev"
        if key == "backend" and (record := self.state.get("backend")):
            mode = "static" if record.meta.get("mode") == "static" else "dev"
        if key in self.catalogue.container_keys:
            self.log("info", f"{t(MessageKey.RESTARTING_SERVICE)} {self.catalogue[key].label}")
            self.docker.restart([key])
            self._wait_healthy([key])
            return
        self.stop_process(key)
        self.start(key, backend_mode=mode)

    def start_all(self, profile: Profile = "dev") -> None:
        started = time.monotonic()
        profile_str = t(MessageKey.DEVELOPMENT) if profile == "dev" else t(MessageKey.PRODUCTION)
        self.log("info", f"{t(MessageKey.STARTING_SYSTEM)} ({profile_str}) …")
        self.start_containers(self.required_containers())
        if profile == "prod":
            if (record := self.state.get("frontend")) and procs.is_alive(record):
                self.stop_process("frontend")
            if (record := self.state.get("backend")) and record.meta.get("mode") != "static":
                self.stop_process("backend")
            self.start_backend("static", with_dependencies=False)
        else:
            if (record := self.state.get("backend")) and record.meta.get("mode") == "static":
                self.stop_process("backend")
            self.start_backend("dev", with_dependencies=False)
            self.start_frontend()
        url = self.backend_url() if profile == "prod" else f"http://127.0.0.1:{self.port('frontend')}"
        self.log("success", f"{t(MessageKey.SYSTEM_RUNNING)} ({time.monotonic() - started:.0f}s) → {url}")

    def stop_all(self, *, include_containers: bool = True) -> None:
        self.log("info", t(MessageKey.STOPPING_SYSTEM))
        for key in ("frontend", "backend"):
            if self.state.get(key):
                self.stop_process(key)
        if include_containers:
            try:
                running = [k for k, c in self.docker.status().items() if c.state == "running"]
            except DockerError:
                running = []
            self.stop_containers(running)
        self.log("success", t(MessageKey.SYSTEM_STOPPED))

    def app_url(self) -> str:
        record = self.state.get("frontend")
        if record and procs.is_alive(record):
            return f"http://127.0.0.1:{self.port('frontend')}"
        return self.backend_url()

    # -------------------------------------------------------------------------
    # One-shot tasks (output streamed line by line)
    # -------------------------------------------------------------------------
    def run_task(
        self, title: str, cmd: Sequence[str], cwd: Path, sink: LineSink, env: dict[str, str] | None = None
    ) -> None:
        self.log("info", f"{title} …")
        sink(f"$ {' '.join(Path(c).name if i == 0 else c for i, c in enumerate(cmd))}")
        try:
            process = subprocess.Popen(
                list(cmd),
                cwd=cwd,
                env={**os.environ, "FORCE_COLOR": "0", "NO_COLOR": "1", **(env or {})},
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
        except OSError as exc:
            raise OperationError(f"{title}: {exc}") from exc
        assert process.stdout is not None
        for line in process.stdout:
            sink(line.rstrip())
        code = process.wait()
        if code != 0:
            raise OperationError(f"{title} {t(MessageKey.TASK_FAILED)} {code})")
        self.log("success", f"{title}: {t(MessageKey.TASK_SUCCEEDED)}")

    def _pnpm(self) -> list[str]:
        cmd = pnpm_command()
        if cmd is None:
            raise OperationError(t(MessageKey.PNPM_NOT_FOUND))
        return cmd

    def build_frontend(self, sink: LineSink) -> None:
        self.run_task("Frontend bauen", [*self._pnpm(), "--filter", "@app/shell", "build"], self.paths.root, sink)

    def manage_users(self, args: Sequence[str]) -> int:
        """Interactive user administration (python -m app.manage); needs the PostgreSQL container."""
        if not self.paths.env_file.is_file():
            raise OperationError(t(MessageKey.ENV_MISSING))
        # Inherits the terminal: the password is read with getpass, never passed as argument
        return subprocess.call([str(self.paths.python), "-m", "app.manage", *args], cwd=self.paths.root)

    def generate_api(self, sink: LineSink) -> None:
        target = self.paths.root / "frontend" / "shared" / "api" / "openapi.json"
        self.run_task(
            "OpenAPI exportieren", [str(self.paths.python), "-m", "app.openapi", str(target)], self.paths.root, sink
        )
        self.run_task(
            "TypeScript-Typen generieren", [*self._pnpm(), "--filter", "@app/api", "generate"], self.paths.root, sink
        )

    # -------------------------------------------------------------------------
    # Tests: always against the data store containers (dedicated test databases)
    # -------------------------------------------------------------------------
    def prepare_test_databases(self) -> dict[str, str]:
        """Starts the containers, resets the test databases and returns the TEST_* environment."""
        if not self.paths.env_file.is_file():
            raise OperationError(t(MessageKey.ENV_MISSING))
        self._ensure_dependencies()
        for key in self.catalogue.container_keys:
            try:
                self.docker.reset_for_tests(key)
            except DockerError as exc:
                raise OperationError(f"{t(MessageKey.PREPARING_TEST_DATABASE)} {self.catalogue[key].label}: {exc}") from exc
        self.log("success", t(MessageKey.TEST_DATABASES_PREPARED))
        return environment_for_tests(self.datastores, self.env)

    def run_tests(self, sink: LineSink, suites: Sequence[TestSuite] = TEST_SUITES) -> None:
        for suite in suites:
            if suite == "unit":
                self.run_task("Frontend-Unit-Tests", [*self._pnpm(), "-r", "test"], self.paths.root, sink)
                continue
            env = self.prepare_test_databases()  # fresh test databases per suite
            if suite == "python":
                cmd = [str(self.paths.python), "-m", "pytest", "-q"]
                self.run_task("Backend-/CLI-Tests", cmd, self.paths.root, sink, env)
            else:
                if self._port_busy_by_app():
                    raise OperationError(t(MessageKey.E2E_NEEDS_PORTS))
                cmd = [*self._pnpm(), "exec", "playwright", "test"]
                env["ADMIN_PYTHON"] = str(self.paths.python)
                self.run_task("E2E-Tests (Playwright)", cmd, self.paths.root, sink, env)

    def _port_busy_by_app(self) -> bool:
        return port_open(self.port("backend")) or port_open(self.port("frontend"))

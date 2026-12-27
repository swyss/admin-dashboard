"""Docker Compose wrapper for the data store containers (one dedicated container per data store)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from admin_cli.datastores import Datastore, required_secrets
from admin_cli.envfile import read_env
from admin_cli.messages import MessageKey, t
from admin_cli.paths import ProjectPaths

PROJECT = "modular-admin"

Runner = Callable[..., subprocess.CompletedProcess[str]]


class DockerError(RuntimeError):
    pass


@dataclass(frozen=True)
class ContainerStatus:
    service: str
    state: str  # running | exited | created | restarting | missing
    health: str  # healthy | starting | unhealthy | ""
    name: str = ""
    image: str = ""
    ports: str = ""
    status: str = ""


@dataclass(frozen=True)
class VolumeInfo:
    name: str
    service: str
    exists: bool
    created: str = ""
    size: str = ""


@dataclass(frozen=True)
class BackupFile:
    path: Path
    size: int
    created: datetime


class DockerManager:
    def __init__(self, paths: ProjectPaths, datastores: tuple[Datastore, ...], runner: Runner = subprocess.run) -> None:
        self._paths = paths
        self._stores = {d.key: d for d in datastores}
        self._run = runner

    @property
    def containers(self) -> tuple[str, ...]:
        return tuple(self._stores)

    # -------------------------------------------------------------------------
    # Low level
    # -------------------------------------------------------------------------
    def _docker(self) -> str:
        exe = shutil.which("docker")
        if exe is None:
            raise DockerError("Docker ist nicht installiert (docker nicht im PATH)")
        return exe

    def compose_cmd(self, *args: str) -> list[str]:
        cmd = [self._docker(), "compose", "-p", PROJECT, "-f", str(self._paths.compose_file)]
        if self._paths.env_file.is_file():
            cmd += ["--env-file", str(self._paths.env_file)]
        return [*cmd, *args]

    def missing_secrets(self) -> list[str]:
        """Secrets compose requires (":?"). Read-only commands get placeholders for them."""
        env = read_env(self._paths.env_file)
        return [k for k in required_secrets(tuple(self._stores.values())) if not env.get(k)]

    def _read_only_env(self) -> dict[str, str]:
        return {**os.environ, **{k: "unset" for k in self.missing_secrets()}}

    def _exec(
        self, cmd: Sequence[str], *, timeout: float = 120, check: bool = True, env: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        try:
            result = self._run(
                list(cmd),
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
                encoding="utf-8",
                errors="replace",
                env=env,
            )
        except subprocess.TimeoutExpired as exc:
            raise DockerError(f"{t(MessageKey.TIMEOUT)}: {' '.join(cmd[1:4])} …") from exc
        except OSError as exc:
            raise DockerError(str(exc)) from exc
        if check and result.returncode != 0:
            raise DockerError(_short_error(result.stderr or result.stdout, result.returncode))
        return result

    def compose(
        self, *args: str, timeout: float = 120, check: bool = True, read_only: bool = False
    ) -> subprocess.CompletedProcess[str]:
        env = self._read_only_env() if read_only else None
        return self._exec(self.compose_cmd(*args), timeout=timeout, check=check, env=env)

    def _validate(self, services: Sequence[str]) -> list[str]:
        unknown = [s for s in services if s not in self._stores]
        if unknown:
            raise DockerError(f"Unbekannter Container: {', '.join(unknown)}")
        return list(services)

    # -------------------------------------------------------------------------
    # Status
    # -------------------------------------------------------------------------
    def status(self) -> dict[str, ContainerStatus]:
        result = self.compose("ps", "-a", "--format", "json", timeout=20, read_only=True)
        entries: list[dict[str, object]] = []
        text = result.stdout.strip()
        if text.startswith("["):
            entries = json.loads(text)
        else:  # newer compose versions: one JSON object per line
            entries = [json.loads(line) for line in text.splitlines() if line.strip()]
        found = {
            str(e.get("Service")): ContainerStatus(
                service=str(e.get("Service")),
                state=str(e.get("State", "")).lower(),
                health=str(e.get("Health", "")).lower(),
                name=str(e.get("Name", "")),
                image=str(e.get("Image", "")),
                ports=_ports(e),
                status=str(e.get("Status", "")),
            )
            for e in entries
        }
        return {s: found.get(s, ContainerStatus(s, "missing", "")) for s in self._stores}

    def compose_services(self) -> list[str]:
        """Services of the effective compose configuration (consistency check with the manifests)."""
        result = self.compose("config", "--services", timeout=30, read_only=True)
        return sorted(line.strip() for line in result.stdout.splitlines() if line.strip())

    # -------------------------------------------------------------------------
    # Lifecycle
    # -------------------------------------------------------------------------
    def up(self, services: Sequence[str]) -> None:
        if missing := self.missing_secrets():
            raise DockerError(
                f"Docker-Setup fehlt ({', '.join(missing)}). python admin.py setup (Oberfläche: Setup › .env erzeugen)"
            )
        self.compose("up", "-d", "--remove-orphans", *self._validate(services), timeout=900)

    def stop(self, services: Sequence[str]) -> None:
        self.compose("stop", *self._validate(services), timeout=120, read_only=True)

    def restart(self, services: Sequence[str]) -> None:
        self.compose("restart", *self._validate(services), timeout=180)

    def logs(self, service: str, lines: int = 200) -> list[str]:
        result = self.compose(
            "logs",
            "--no-color",
            "--tail",
            str(lines),
            *self._validate([service]),
            timeout=30,
            check=False,
            read_only=True,
        )
        return (result.stdout + result.stderr).splitlines()[-lines:]

    # -------------------------------------------------------------------------
    # Data (volumes, backups)
    # -------------------------------------------------------------------------
    def volumes(self) -> list[VolumeInfo]:
        result = self._exec(
            [
                self._docker(),
                "volume",
                "ls",
                "--format",
                "json",
                "--filter",
                f"label=com.docker.compose.project={PROJECT}",
            ],
            timeout=20,
        )
        existing = {}
        for line in result.stdout.splitlines():
            if line.strip():
                item = json.loads(line)
                existing[item["Name"]] = item
        sizes = self._volume_sizes()
        infos = []
        for service, store in self._stores.items():
            for short in store.volumes:
                full = f"{PROJECT}_{short}"
                item = existing.get(full)
                infos.append(
                    VolumeInfo(
                        name=full,
                        service=service,
                        exists=item is not None,
                        created=str(item.get("CreatedAt", ""))[:19] if item else "",
                        size=sizes.get(full, ""),
                    )
                )
        return infos

    def _volume_sizes(self) -> dict[str, str]:
        result = self._exec([self._docker(), "system", "df", "-v", "--format", "json"], timeout=60, check=False)
        try:
            data = json.loads(result.stdout or "{}")
        except json.JSONDecodeError:
            return {}
        return {str(v.get("Name")): str(v.get("Size", "")) for v in data.get("Volumes", []) or []}

    def reset_volumes(self, service: str) -> list[str]:
        """Removes the container and its volumes (all data of the service is lost)."""
        self._validate([service])
        self.compose("rm", "--stop", "--force", "--volumes", service, timeout=120, read_only=True)
        removed = []
        for short in self._stores[service].volumes:
            name = f"{PROJECT}_{short}"
            result = self._exec([self._docker(), "volume", "rm", name], timeout=60, check=False)
            if result.returncode == 0:
                removed.append(name)
        return removed

    # -------------------------------------------------------------------------
    # Tests: reset commands from the manifests (executed inside the container)
    # -------------------------------------------------------------------------
    def reset_for_tests(self, service: str) -> None:
        command = self._stores[self._validate([service])[0]].test_reset
        if command:
            self.compose("exec", "-T", service, *command, timeout=120)

    # -------------------------------------------------------------------------
    # Backups (backup = "pg_dump": PostgreSQL images, credentials from the container env)
    # -------------------------------------------------------------------------
    def backup_capable(self) -> list[str]:
        return [k for k, s in self._stores.items() if s.backup == "pg_dump"]

    def _backup_dir(self, service: str) -> Path:
        if service not in self.backup_capable():
            raise DockerError(f"{service}: keine Backups vorgesehen")
        return self._paths.backups_dir / service

    def backup(self, service: str) -> Path:
        """pg_dump (custom format) via the running container into backups/<service>/."""
        target_dir = self._backup_dir(service)
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"{service}-{datetime.now():%Y%m%d-%H%M%S}.dump"
        script = 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc'
        cmd = self.compose_cmd("exec", "-T", service, "sh", "-c", script)
        with target.open("wb") as out:
            result = subprocess.run(cmd, stdout=out, stderr=subprocess.PIPE, timeout=600, check=False)
        if result.returncode != 0:
            target.unlink(missing_ok=True)
            raise DockerError(result.stderr.decode(errors="replace").strip()[-300:] or "pg_dump fehlgeschlagen")
        return target

    def restore(self, service: str, backup: Path) -> None:
        directory = self._backup_dir(service)
        if not backup.is_file() or backup.parent.resolve() != directory.resolve():
            raise DockerError(t(MessageKey.INVALID_BACKUP_FILE))
        script = 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner'
        cmd = self.compose_cmd("exec", "-T", service, "sh", "-c", script)
        with backup.open("rb") as source:
            result = subprocess.run(cmd, stdin=source, capture_output=True, timeout=600, check=False)
        if result.returncode != 0:
            raise DockerError(result.stderr.decode(errors="replace").strip()[-500:] or "pg_restore fehlgeschlagen")

    def backups(self) -> list[BackupFile]:
        files: list[Path] = []
        for service in self.backup_capable():
            directory = self._paths.backups_dir / service
            if directory.is_dir():
                files.extend(directory.glob("*.dump"))
        files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return [BackupFile(p, p.stat().st_size, datetime.fromtimestamp(p.stat().st_mtime)) for p in files]


def _short_error(output: str, code: int) -> str:
    lines = [ln.strip() for ln in output.strip().splitlines() if ln.strip()]
    if not lines:
        return f"docker exit {code}"
    message = lines[-1]
    if (
        "Cannot connect to the Docker daemon" in output
        or "docker_engine" in output
        or "dockerDesktopLinuxEngine" in output
    ):
        return "Docker läuft nicht (Docker Desktop starten)"
    return message[:160]


def _ports(entry: dict[str, object]) -> str:
    publishers = entry.get("Publishers")
    if isinstance(publishers, list):
        mapped = {
            f"{p.get('URL')}:{p.get('PublishedPort')}"
            for p in publishers
            if isinstance(p, dict) and p.get("PublishedPort")
        }
        if mapped:
            return ", ".join(sorted(mapped))
    return str(entry.get("Ports", ""))

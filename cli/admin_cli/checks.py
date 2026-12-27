"""Prerequisite checks, port and HTTP probes."""

from __future__ import annotations

import re
import shutil
import socket
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import httpx

from admin_cli.datastores import Datastore
from admin_cli.envfile import read_env
from admin_cli.messages import MessageKey, t
from admin_cli.paths import ProjectPaths

if TYPE_CHECKING:
    from admin_cli.docker import DockerManager

Level = Literal["ok", "warn", "error"]


@dataclass(frozen=True)
class Check:
    name: str
    level: Level
    found: str
    hint: str = ""


def run_version(cmd: list[str], timeout: float = 15) -> str | None:
    exe = shutil.which(cmd[0])
    if exe is None:
        return None
    try:
        result = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    output = (result.stdout or result.stderr).strip()
    return output.splitlines()[0] if result.returncode == 0 and output else None


def _major(version: str | None) -> int:
    match = re.search(r"(\d+)\.", version or "")
    return int(match.group(1)) if match else 0


def pnpm_command() -> list[str] | None:
    if exe := shutil.which("pnpm"):
        return [exe]
    if corepack := shutil.which("corepack"):
        return [corepack, "pnpm"]
    return None


def docker_daemon() -> tuple[bool, str]:
    if shutil.which("docker") is None:
        return False, t(MessageKey.DOCKER_NOT_FOUND)
    version = run_version(["docker", "info", "--format", "{{.ServerVersion}}"], timeout=10)
    return (True, version) if version else (False, t(MessageKey.DOCKER_REQUIRED))


def prerequisites(
    paths: ProjectPaths, stores: tuple[Datastore, ...], docker: DockerManager | None = None
) -> list[Check]:
    checks: list[Check] = []
    py = sys.version.split()[0]
    py_ok = sys.version_info >= (3, 12)
    checks.append(Check("Python", "ok" if py_ok else "error", py, "" if py_ok else "Python ≥ 3.12"))

    poetry = run_version(["poetry", "--version"])
    checks.append(
        Check(
            "Poetry",
            "ok" if poetry else "warn",
            poetry or "nicht gefunden",
            "" if poetry else "docs/01-installation.md",
        )
    )
    venv = paths.root / ".venv"
    in_venv = Path(sys.prefix).resolve() == venv.resolve()
    checks.append(
        Check(
            "Projekt-Umgebung",
            "ok" if in_venv else "warn",
            ".venv" if in_venv else f"läuft ausserhalb von .venv ({sys.prefix})",
            "" if in_venv else "mit python admin.py starten",
        )
    )

    git = run_version(["git", "--version"])
    checks.append(
        Check(
            "Git",
            "ok" if git else "warn",
            git or "nicht gefunden",
            "" if git else "für Notizen, Aufgaben und Ausgaben nötig (git-scm.com)",
        )
    )

    node = run_version(["node", "--version"])
    node_level: Level = "ok" if _major(node) >= 22 else "error"
    checks.append(Check("Node.js", node_level, node or "nicht gefunden", "" if node_level == "ok" else "Node.js ≥ 22"))

    pnpm = pnpm_command()
    pnpm_version = run_version([*pnpm, "--version"]) if pnpm else None
    checks.append(
        Check(
            "pnpm",
            "ok" if pnpm_version else "error",
            pnpm_version or "nicht gefunden",
            "" if pnpm_version else "corepack enable",
        )
    )

    docker_ok, docker_info = docker_daemon()
    checks.append(
        Check("Docker", "ok" if docker_ok else "error", docker_info, "" if docker_ok else "Docker Desktop starten")
    )
    checks.append(
        Check("Datenbanken", "ok", " · ".join(f"{s.title}" for s in stores), f"{len(stores)} Container definiert")
    )
    if docker_ok and docker is not None:
        checks.append(_compose_consistency(stores, docker))

    env = read_env(paths.env_file)
    missing = [k for k in _required_env(stores) if not env.get(k)]
    if not paths.env_file.is_file():
        checks.append(Check(".env", "error", "fehlt", "python admin.py setup"))
    elif missing:
        hint = "python admin.py setup --force (neue Datenbank hinzugefügt?)"
        checks.append(Check(".env", "error", f"unvollständig: {', '.join(missing)}", hint))
    else:
        checks.append(Check(".env", "ok", "vollständig"))
    if paths.env_file.is_file():
        key_ok = len(env.get("SETTINGS_SECRET_KEY", "")) >= 32
        checks.append(
            Check(
                "Einstellungs-Schlüssel",
                "ok" if key_ok else "warn",
                "gesetzt" if key_ok else "fehlt",
                "" if key_ok else "SETTINGS_SECRET_KEY (≥ 32 Zeichen) in .env, sonst Tokens nur über .env",
            )
        )
    deps_ok = paths.vite_js.is_file()
    checks.append(
        Check(
            "Frontend-Abhängigkeiten",
            "ok" if deps_ok else "error",
            "installiert" if deps_ok else "fehlen",
            "" if deps_ok else "pnpm install (docs/01-installation.md)",
        )
    )
    dist_ok = (paths.dist_dir / "index.html").is_file()
    checks.append(
        Check(
            "Frontend-Build",
            "ok" if dist_ok else "warn",
            "vorhanden" if dist_ok else "fehlt",
            "" if dist_ok else "nur für Produktionsmodus nötig",
        )
    )
    return checks


def port_open(port: int, host: str = "127.0.0.1", timeout: float = 0.3) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        return sock.connect_ex((host, port)) == 0


def http_json(url: str, timeout: float = 1.5) -> dict[str, object] | None:
    try:
        response = httpx.get(url, timeout=timeout)
        return response.json() if response.status_code == 200 else None
    except (httpx.HTTPError, ValueError):
        return None


def _required_env(stores: tuple[Datastore, ...]) -> list[str]:
    return [name for s in stores for name in (*s.secrets, *s.derived)]


def _compose_consistency(stores: tuple[Datastore, ...], docker: DockerManager) -> Check:
    """Every manifest needs an include in docker/compose.yaml and vice versa."""
    from admin_cli.docker import DockerError

    try:
        services = set(docker.compose_services())
    except DockerError as exc:
        return Check("Compose", "error", str(exc), "docker/compose.yaml prüfen")
    keys = {s.key for s in stores}
    if services == keys:
        return Check("Compose", "ok", f"{len(services)} Dienste, passend zu den Manifesten")
    problems = []
    if keys - services:
        problems.append(f"nicht eingebunden: {', '.join(sorted(keys - services))}")
    if services - keys:
        problems.append(f"ohne Manifest: {', '.join(sorted(services - keys))}")
    return Check("Compose", "error", "; ".join(problems), "include in docker/compose.yaml bzw. datastore.toml ergänzen")

"""Detached process management.

Processes are started in their own session/process group without a console,
with output redirected to a log file. They keep running when the CLI or its
terminal is closed; the CLI re-attaches via the PID + create time in the state file.
"""

from __future__ import annotations

import contextlib
import os
import subprocess
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import psutil

from admin_cli.paths import IS_WINDOWS
from admin_cli.state import ProcessRecord

MAX_LOG_BYTES = 5 * 1024 * 1024
CREATE_TIME_TOLERANCE = 1.0

if IS_WINDOWS:  # pragma: no cover - platform specific
    _DETACHED = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP  # type: ignore[attr-defined, unused-ignore]
    _BREAKAWAY = 0x01000000  # CREATE_BREAKAWAY_FROM_JOB: survive terminals that kill their job on close


@dataclass(frozen=True)
class Spawned:
    pid: int
    create_time: float


def rotate_log(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size > MAX_LOG_BYTES:
        backup = path.with_suffix(path.suffix + ".1")
        backup.unlink(missing_ok=True)
        path.replace(backup)


def spawn_detached(cmd: Sequence[str], cwd: Path, env: Mapping[str, str], log_path: Path) -> Spawned:
    rotate_log(log_path)
    with log_path.open("ab") as log:
        log.write(f"\n=== {time.strftime('%Y-%m-%d %H:%M:%S')} START {' '.join(cmd)}\n".encode())
        log.flush()
        kwargs: dict[str, object] = {
            "cwd": cwd,
            "env": dict(env),
            "stdin": subprocess.DEVNULL,
            "stdout": log,
            "stderr": subprocess.STDOUT,
            "close_fds": True,
        }
        if IS_WINDOWS:  # pragma: no cover - platform specific
            try:
                process = subprocess.Popen(list(cmd), creationflags=_DETACHED | _BREAKAWAY, **kwargs)  # type: ignore[call-overload]
            except OSError:  # job does not allow breakaway
                process = subprocess.Popen(list(cmd), creationflags=_DETACHED, **kwargs)  # type: ignore[call-overload]
        else:
            # New session: no SIGHUP when the terminal closes
            process = subprocess.Popen(list(cmd), start_new_session=True, **kwargs)  # type: ignore[call-overload]
    _children[process.pid] = process  # reaped while this CLI runs (no zombies)
    return Spawned(process.pid, psutil.Process(process.pid).create_time())


_children: dict[int, subprocess.Popen[bytes]] = {}


def exit_code(pid: int) -> int | None:
    """Exit code of a process started by this CLI instance (None if unknown/running)."""
    child = _children.get(pid)
    if child is None:
        return None
    try:
        return child.wait(timeout=2)
    except subprocess.TimeoutExpired:
        return None


def _reap() -> None:
    # poll() collects finished children (no zombies); handles are kept for exit_code()
    for child in list(_children.values()):
        child.poll()


def process_of(record: ProcessRecord) -> psutil.Process | None:
    """Returns the live process for a record (PID reuse is detected via create time)."""
    _reap()
    try:
        process = psutil.Process(record.pid)
        if abs(process.create_time() - record.create_time) > CREATE_TIME_TOLERANCE:
            return None
        if process.status() == psutil.STATUS_ZOMBIE:
            return None
        return process
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return None


def is_alive(record: ProcessRecord) -> bool:
    return process_of(record) is not None


def stop_tree(record: ProcessRecord, timeout: float = 10.0) -> bool:
    """Terminates the process and all children; kills what does not exit in time.

    POSIX: SIGTERM (graceful shutdown). Windows: TerminateProcess (no console signals
    for detached processes).
    """
    root = process_of(record)
    if root is None:
        return False
    try:
        procs = [root, *root.children(recursive=True)]
    except psutil.NoSuchProcess:
        return False
    for proc in procs:
        with contextlib.suppress(psutil.NoSuchProcess):
            proc.terminate()
    _gone, alive = psutil.wait_procs(procs, timeout=timeout)
    for proc in alive:
        with contextlib.suppress(psutil.NoSuchProcess):
            proc.kill()
    psutil.wait_procs(alive, timeout=3)
    _reap()
    return True


def tail(path: Path, lines: int = 200, max_bytes: int = 256 * 1024) -> list[str]:
    """Last lines of a (possibly large) log file."""
    if not path.is_file():
        return []
    with path.open("rb") as handle:
        handle.seek(0, os.SEEK_END)
        size = handle.tell()
        handle.seek(max(0, size - max_bytes))
        data = handle.read().decode("utf-8", errors="replace")
    return data.splitlines()[-lines:]

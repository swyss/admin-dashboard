"""Persistent record of processes started by the CLI (survives closing the CLI)."""

from __future__ import annotations

import json
import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class ProcessRecord:
    name: str
    pid: int
    create_time: float
    cmd: list[str]
    cwd: str
    log: str
    started_at: float
    meta: dict[str, Any] = field(default_factory=dict)


class StateLockError(RuntimeError):
    pass


class StateStore:
    """JSON state file guarded by a lock file (several CLI instances may run)."""

    STALE_LOCK_SECONDS = 30

    def __init__(self, path: Path, lock_path: Path) -> None:
        self._path = path
        self._lock = lock_path

    @contextmanager
    def _locked(self, timeout: float = 5.0) -> Iterator[None]:
        self._lock.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + timeout
        while True:
            try:
                fd = os.open(self._lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                break
            except FileExistsError:
                try:
                    if time.time() - self._lock.stat().st_mtime > self.STALE_LOCK_SECONDS:
                        self._lock.unlink(missing_ok=True)  # left behind by a crashed CLI
                        continue
                except FileNotFoundError:
                    continue
                if time.monotonic() > deadline:
                    raise StateLockError(f"State is locked ({self._lock})") from None
                time.sleep(0.05)
        try:
            yield
        finally:
            self._lock.unlink(missing_ok=True)

    def _read(self) -> dict[str, ProcessRecord]:
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
        return {name: ProcessRecord(**data) for name, data in raw.get("processes", {}).items()}

    def _write(self, records: dict[str, ProcessRecord]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps({"processes": {k: asdict(v) for k, v in records.items()}}, indent=2), encoding="utf-8"
        )
        tmp.replace(self._path)

    def all(self) -> dict[str, ProcessRecord]:
        with self._locked():
            return self._read()

    def get(self, name: str) -> ProcessRecord | None:
        return self.all().get(name)

    def put(self, record: ProcessRecord) -> None:
        with self._locked():
            records = self._read()
            records[record.name] = record
            self._write(records)

    def remove(self, name: str) -> None:
        with self._locked():
            records = self._read()
            if records.pop(name, None) is not None:
                self._write(records)

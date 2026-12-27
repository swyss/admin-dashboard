"""System monitor: host resources (psutil) and statistics of the data store containers."""

from __future__ import annotations

import asyncio
import logging
import os
import platform
import socket
import sys
import time
from collections import deque
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import psutil
import redis
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app import __version__
from app.models.monitoring import (
    DatastoreStat,
    DiskUsage,
    ProcessInfo,
    SystemOverview,
    TemperatureReading,
    UsagePoint,
)
from app.services.db import Database

logger = logging.getLogger(__name__)
HISTORY_POINTS = 120
PSEUDO_FS = {"tmpfs", "devtmpfs", "squashfs", "overlay", "proc", "sysfs", "cgroup", "cgroup2", "autofs", "devfs"}


class SystemMonitor:
    def __init__(self, *, clock: Callable[[], float] = time.time) -> None:
        self._clock = clock
        self._history: deque[UsagePoint] = deque(maxlen=HISTORY_POINTS)
        self._started = clock()
        self._per_core: list[float] = []
        self._cpu = 0.0
        psutil.cpu_percent(percpu=True)  # prime: the first call always returns 0

    def sample(self) -> None:
        self._per_core = psutil.cpu_percent(percpu=True)
        self._cpu = round(sum(self._per_core) / len(self._per_core), 1) if self._per_core else 0.0
        memory = psutil.virtual_memory().percent
        self._history.append(UsagePoint(time=datetime.fromtimestamp(self._clock(), UTC), cpu=self._cpu, memory=memory))

    def overview(self, include_processes: bool) -> SystemOverview:
        now = self._clock()
        boot = psutil.boot_time()
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()
        freq = psutil.cpu_freq() if hasattr(psutil, "cpu_freq") else None
        processes, count = _processes() if include_processes else ([], len(psutil.pids()))
        return SystemOverview(
            hostname=socket.gethostname(),
            os=f"{platform.system()} {platform.release()}",
            python=platform.python_version(),
            app_version=__version__,
            generated_at=datetime.fromtimestamp(now, UTC),
            boot_time=datetime.fromtimestamp(boot, UTC),
            uptime_seconds=max(0.0, now - boot),
            process_uptime_seconds=max(0.0, now - self._started),
            cpu_count=psutil.cpu_count() or 1,
            cpu_physical=psutil.cpu_count(logical=False),
            cpu_percent=self._cpu,
            cpu_per_core=[round(v, 1) for v in self._per_core],
            cpu_frequency_mhz=round(freq.current, 0) if freq and freq.current else None,
            load_average=[round(v, 2) for v in os.getloadavg()] if hasattr(os, "getloadavg") else None,
            memory_total=memory.total,
            memory_used=memory.total - memory.available,
            memory_available=memory.available,
            memory_percent=memory.percent,
            swap_total=swap.total,
            swap_used=swap.used,
            swap_percent=swap.percent,
            disks=_disks(),
            temperatures=_temperatures(),
            processes=processes,
            process_count=count,
            history=list(self._history),
        )


def _disks() -> list[DiskUsage]:
    disks: list[DiskUsage] = []
    seen: set[str] = set()
    for part in psutil.disk_partitions(all=False):
        if part.fstype in PSEUDO_FS or part.mountpoint in seen or "cdrom" in part.opts:
            continue
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except (PermissionError, OSError):
            continue
        seen.add(part.mountpoint)
        disks.append(
            DiskUsage(
                mountpoint=part.mountpoint,
                device=part.device,
                fstype=part.fstype,
                total=usage.total,
                used=usage.used,
                free=usage.free,
                percent=usage.percent,
            )
        )
    return disks[:20]


def _temperatures() -> list[TemperatureReading]:
    reader = getattr(psutil, "sensors_temperatures", None)
    if reader is None:
        return []
    try:
        sensors = reader()
    except (OSError, RuntimeError):
        return []
    readings = []
    for sensor, entries in sensors.items():
        for i, e in enumerate(entries):
            readings.append(
                TemperatureReading(sensor=sensor, label=e.label or f"{sensor} {i}", current=e.current, high=e.high)
            )
    return readings[:24]


def _processes(limit: int = 12) -> tuple[list[ProcessInfo], int]:
    items: list[ProcessInfo] = []
    count = 0
    for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "memory_info", "status"]):
        count += 1
        info = proc.info
        if info.get("memory_info") is None:
            continue
        items.append(
            ProcessInfo(
                pid=info["pid"],
                name=(info.get("name") or "?")[:60],
                cpu_percent=round(info.get("cpu_percent") or 0.0, 1),
                memory_percent=round(info.get("memory_percent") or 0.0, 2),
                memory_rss=info["memory_info"].rss,
                status=str(info.get("status") or ""),
            )
        )
    items.sort(key=lambda p: (p.cpu_percent, p.memory_percent), reverse=True)
    return items[:limit], count


# -----------------------------------------------------------------------------
# Data stores
# -----------------------------------------------------------------------------
def postgres_stats(db: Database) -> DatastoreStat:
    started = time.perf_counter()
    try:
        with db.engine.connect() as conn:
            row = conn.execute(
                text(
                    "SELECT current_setting('server_version') AS version, "
                    "pg_database_size(current_database()) AS size, "
                    "EXTRACT(EPOCH FROM now() - pg_postmaster_start_time()) AS uptime, "
                    "(SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()) AS connections, "
                    "current_setting('max_connections') AS max_connections, "
                    "(SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public') AS tables"
                )
            ).one()
    except SQLAlchemyError as exc:
        logger.warning("PostgreSQL statistics failed: %s", type(exc).__name__)
        return DatastoreStat(key="postgres", name="PostgreSQL", ok=False, details={})
    return DatastoreStat(
        key="postgres",
        name="PostgreSQL",
        ok=True,
        version=str(row.version).split()[0],
        latency_ms=round((time.perf_counter() - started) * 1000, 2),
        uptime_seconds=float(row.uptime),
        details={
            "size": str(int(row.size)),
            "connections": f"{row.connections}/{row.max_connections}",
            "tables": str(row.tables),
        },
    )


def redis_stats(client: redis.Redis) -> DatastoreStat:
    started = time.perf_counter()
    try:
        info: dict[str, Any] = client.info()
        keys = client.dbsize()
    except redis.RedisError as exc:
        logger.warning("Redis statistics failed: %s", type(exc).__name__)
        return DatastoreStat(key="redis", name="Redis", ok=False, details={})
    hits, misses = int(info.get("keyspace_hits", 0)), int(info.get("keyspace_misses", 0))
    return DatastoreStat(
        key="redis",
        name="Redis",
        ok=True,
        version=str(info.get("redis_version", "")) or None,
        latency_ms=round((time.perf_counter() - started) * 1000, 2),
        uptime_seconds=float(info.get("uptime_in_seconds", 0)),
        details={
            "memory": str(info.get("used_memory", 0)),
            "clients": str(info.get("connected_clients", 0)),
            "keys": str(keys),
            "ops": str(info.get("instantaneous_ops_per_sec", 0)),
            "hitRate": f"{hits / (hits + misses):.3f}" if hits + misses else "",
        },
    )


async def influx_stats(ping: Callable[[], Any]) -> DatastoreStat:
    started = time.perf_counter()
    ok = bool(await ping())
    return DatastoreStat(
        key="influx",
        name="InfluxDB",
        ok=ok,
        latency_ms=round((time.perf_counter() - started) * 1000, 2) if ok else None,
        details={},
    )


async def gather_datastores(db: Database, client: redis.Redis, ping: Callable[[], Any]) -> list[DatastoreStat]:
    pg, rd = await asyncio.gather(asyncio.to_thread(postgres_stats, db), asyncio.to_thread(redis_stats, client))
    return [pg, rd, await influx_stats(ping)]


def python_runtime() -> str:
    return sys.version.split()[0]

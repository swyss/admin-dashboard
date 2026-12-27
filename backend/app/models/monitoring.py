"""Network and system monitoring models (host running the backend)."""

from __future__ import annotations

from datetime import datetime

from .base import ApiModel


# -----------------------------------------------------------------------------
# Network
# -----------------------------------------------------------------------------
class InterfaceAddress(ApiModel):
    family: str  # ipv4 | ipv6 | mac
    address: str
    netmask: str | None = None


class NetworkInterface(ApiModel):
    name: str
    is_up: bool
    speed_mbps: int | None
    mtu: int | None
    addresses: list[InterfaceAddress]
    rx_bytes: int
    tx_bytes: int
    rx_rate: float  # bytes/s
    tx_rate: float
    errors_in: int
    errors_out: int
    drops_in: int
    drops_out: int


class ThroughputPoint(ApiModel):
    time: datetime
    rx_rate: float
    tx_rate: float


class ConnectionState(ApiModel):
    state: str
    count: int


class ListeningPort(ApiModel):
    port: int
    protocol: str
    address: str


class ProbeSample(ApiModel):
    time: datetime
    ok: bool
    latency_ms: float | None


class ProbeResult(ApiModel):
    name: str
    host: str
    port: int
    ok: bool | None  # None: not probed yet
    latency_ms: float | None
    dns_ms: float | None
    error: str | None
    checked_at: datetime | None
    availability: float | None  # share of successful probes in the history (0..1)
    history: list[ProbeSample]


class NetworkOverview(ApiModel):
    hostname: str
    generated_at: datetime
    interfaces: list[NetworkInterface]
    throughput: list[ThroughputPoint]  # all interfaces, without loopback
    connections: list[ConnectionState]
    connections_available: bool
    listening: list[ListeningPort]
    probes: list[ProbeResult]
    probe_interval_seconds: int


# -----------------------------------------------------------------------------
# System
# -----------------------------------------------------------------------------
class UsagePoint(ApiModel):
    time: datetime
    cpu: float
    memory: float


class DiskUsage(ApiModel):
    mountpoint: str
    device: str
    fstype: str
    total: int
    used: int
    free: int
    percent: float


class ProcessInfo(ApiModel):
    pid: int
    name: str
    cpu_percent: float
    memory_percent: float
    memory_rss: int
    status: str


class TemperatureReading(ApiModel):
    sensor: str
    label: str
    current: float
    high: float | None


class DatastoreStat(ApiModel):
    key: str
    name: str
    ok: bool
    version: str | None = None
    latency_ms: float | None = None
    uptime_seconds: float | None = None
    details: dict[str, str]


class SystemOverview(ApiModel):
    hostname: str
    os: str
    python: str
    app_version: str
    generated_at: datetime
    boot_time: datetime
    uptime_seconds: float
    process_uptime_seconds: float
    cpu_count: int
    cpu_physical: int | None
    cpu_percent: float
    cpu_per_core: list[float]
    cpu_frequency_mhz: float | None
    load_average: list[float] | None
    memory_total: int
    memory_used: int
    memory_available: int
    memory_percent: float
    swap_total: int
    swap_used: int
    swap_percent: float
    disks: list[DiskUsage]
    temperatures: list[TemperatureReading]
    processes: list[ProcessInfo]  # administrators only
    process_count: int
    history: list[UsagePoint]

"""Network monitor: interfaces/throughput from the host (psutil) and TCP probes.

Probe targets come exclusively from the configuration (NETWORK_TARGETS),
never from requests: the API cannot be abused for port scans (SSRF).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import socket
import time
from collections import Counter, deque
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import psutil

from app.core.validators import ProbeTarget
from app.models.monitoring import (
    ConnectionState,
    InterfaceAddress,
    ListeningPort,
    NetworkInterface,
    NetworkOverview,
    ProbeResult,
    ProbeSample,
    ThroughputPoint,
)

logger = logging.getLogger(__name__)

HISTORY_POINTS = 120


@dataclass
class _ProbeState:
    target: ProbeTarget
    ok: bool | None = None
    latency_ms: float | None = None
    dns_ms: float | None = None
    error: str | None = None
    checked_at: datetime | None = None
    history: deque[ProbeSample] = field(default_factory=lambda: deque(maxlen=HISTORY_POINTS))


async def probe(target: ProbeTarget, limit_seconds: float) -> tuple[bool, float | None, float | None, str | None]:
    """Resolves and opens a TCP connection. Returns (ok, connect_ms, dns_ms, error)."""
    loop = asyncio.get_running_loop()
    started = time.perf_counter()
    try:
        infos = await asyncio.wait_for(
            loop.getaddrinfo(target.host, target.port, type=socket.SOCK_STREAM), timeout=limit_seconds
        )
    except (TimeoutError, OSError):
        return False, None, None, "dns failed"
    dns_ms = (time.perf_counter() - started) * 1000
    family, _, _, _, address = infos[0]
    started = time.perf_counter()
    try:
        _reader, writer = await asyncio.wait_for(
            asyncio.open_connection(str(address[0]), int(address[1]), family=family), timeout=limit_seconds
        )
    except TimeoutError:
        return False, None, round(dns_ms, 2), "timeout"
    except ConnectionRefusedError:
        return False, None, round(dns_ms, 2), "refused"
    except OSError:
        return False, None, round(dns_ms, 2), "unreachable"
    latency = (time.perf_counter() - started) * 1000
    writer.close()
    with contextlib.suppress(OSError):
        await writer.wait_closed()
    return True, round(latency, 2), round(dns_ms, 2), None


class NetworkMonitor:
    def __init__(
        self,
        targets: list[ProbeTarget],
        probe_interval: int,
        probe_timeout: float,
        *,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._probes = [_ProbeState(t) for t in targets]
        self.probe_interval = probe_interval
        self._timeout = probe_timeout
        self._clock = clock
        self._last_counters: dict[str, tuple[float, int, int]] = {}
        self._rates: dict[str, tuple[float, float]] = {}
        self._throughput: deque[ThroughputPoint] = deque(maxlen=HISTORY_POINTS)
        self._last_probe = 0.0

    # -- Sampling (background loop) ----------------------------------------------
    def sample_interfaces(self) -> None:
        now = self._clock()
        counters = psutil.net_io_counters(pernic=True)
        total_rx = total_tx = 0.0
        for name, c in counters.items():
            previous = self._last_counters.get(name)
            if previous is not None and now > previous[0]:
                elapsed = now - previous[0]
                # Counter reset (interface restarted): treat as zero
                rx = max(0, c.bytes_recv - previous[1]) / elapsed
                tx = max(0, c.bytes_sent - previous[2]) / elapsed
                self._rates[name] = (rx, tx)
                if not _is_loopback(name):
                    total_rx += rx
                    total_tx += tx
            self._last_counters[name] = (now, c.bytes_recv, c.bytes_sent)
        if self._rates:
            self._throughput.append(
                ThroughputPoint(
                    time=datetime.fromtimestamp(now, UTC), rx_rate=round(total_rx, 1), tx_rate=round(total_tx, 1)
                )
            )

    def reconfigure(self, targets: list[ProbeTarget], probe_interval: int, probe_timeout: float) -> None:
        """Applies new targets live; unchanged targets keep their state and history."""
        existing = {s.target: s for s in self._probes}
        self._probes = [existing.get(t) or _ProbeState(t) for t in targets]
        self.probe_interval = probe_interval
        self._timeout = probe_timeout
        self._last_probe = 0.0  # probe the new targets at the next loop

    def probe_summary(self) -> tuple[int, int]:
        """(reachable, total) of the configured targets; unchecked targets count as unreachable."""
        return sum(1 for s in self._probes if s.ok), len(self._probes)

    async def run_probes(self, force: bool = False) -> None:
        now = self._clock()
        if not force and now - self._last_probe < self.probe_interval:
            return
        self._last_probe = now
        probes = self._probes  # reconfigure() may swap the list while probing
        results = await asyncio.gather(*(probe(s.target, self._timeout) for s in probes))
        stamp = datetime.fromtimestamp(now, UTC)
        for state, (ok, latency, dns_ms, error) in zip(probes, results, strict=True):
            state.ok, state.latency_ms, state.dns_ms, state.error, state.checked_at = ok, latency, dns_ms, error, stamp
            state.history.append(ProbeSample(time=stamp, ok=ok, latency_ms=latency))

    # -- Snapshot ----------------------------------------------------------------
    def overview(self) -> NetworkOverview:
        stats = psutil.net_if_stats()
        addresses = psutil.net_if_addrs()
        counters = psutil.net_io_counters(pernic=True)
        interfaces = []
        for name in sorted(set(stats) | set(counters)):
            st = stats.get(name)
            c = counters.get(name)
            rx_rate, tx_rate = self._rates.get(name, (0.0, 0.0))
            interfaces.append(
                NetworkInterface(
                    name=name,
                    is_up=bool(st and st.isup),
                    speed_mbps=st.speed if st and st.speed > 0 else None,
                    mtu=st.mtu if st and st.mtu > 0 else None,
                    addresses=[_address(a) for a in addresses.get(name, []) if _family(a.family)],
                    rx_bytes=c.bytes_recv if c else 0,
                    tx_bytes=c.bytes_sent if c else 0,
                    rx_rate=round(rx_rate, 1),
                    tx_rate=round(tx_rate, 1),
                    errors_in=c.errin if c else 0,
                    errors_out=c.errout if c else 0,
                    drops_in=c.dropin if c else 0,
                    drops_out=c.dropout if c else 0,
                )
            )
        states, listening, available = _connections()
        return NetworkOverview(
            hostname=socket.gethostname(),
            generated_at=datetime.fromtimestamp(self._clock(), UTC),
            interfaces=interfaces,
            throughput=list(self._throughput),
            connections=states,
            connections_available=available,
            listening=listening,
            probes=[_probe_result(s) for s in self._probes],
            probe_interval_seconds=self.probe_interval,
        )


def _is_loopback(name: str) -> bool:
    return name == "lo" or name.lower().startswith(("loopback", "lo0"))


def _family(family: int) -> str | None:
    if family == socket.AF_INET:
        return "ipv4"
    if family == socket.AF_INET6:
        return "ipv6"
    if family == psutil.AF_LINK:
        return "mac"
    return None


def _address(addr: Any) -> InterfaceAddress:
    return InterfaceAddress(family=_family(addr.family) or "other", address=addr.address, netmask=addr.netmask)


def _connections() -> tuple[list[ConnectionState], list[ListeningPort], bool]:
    try:
        conns = psutil.net_connections(kind="inet")
    except (psutil.AccessDenied, PermissionError):
        return [], [], False
    counts: Counter[str] = Counter()
    listening: dict[tuple[int, str, str], ListeningPort] = {}
    for conn in conns:
        proto = "tcp" if conn.type == socket.SOCK_STREAM else "udp"
        if proto == "tcp":
            counts[conn.status] += 1
        if conn.laddr and (conn.status == psutil.CONN_LISTEN or (proto == "udp" and not conn.raddr)):
            key = (conn.laddr.port, proto, conn.laddr.ip)
            listening[key] = ListeningPort(port=conn.laddr.port, protocol=proto, address=conn.laddr.ip)
    states = [ConnectionState(state=s, count=n) for s, n in counts.most_common()]
    return states, sorted(listening.values(), key=lambda p: (p.port, p.protocol, p.address))[:100], True


def _probe_result(state: _ProbeState) -> ProbeResult:
    history = list(state.history)
    availability = sum(1 for s in history if s.ok) / len(history) if history else None
    return ProbeResult(
        name=state.target.name,
        host=state.target.host,
        port=state.target.port,
        ok=state.ok,
        latency_ms=state.latency_ms,
        dns_ms=state.dns_ms,
        error=state.error,
        checked_at=state.checked_at,
        availability=round(availability, 4) if availability is not None else None,
        history=history,
    )

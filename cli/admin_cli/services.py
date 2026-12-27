"""Service catalogue and status model."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from admin_cli.datastores import Datastore


class Kind(StrEnum):
    PROCESS = "process"
    CONTAINER = "container"


class State(StrEnum):
    RUNNING = "running"
    STARTING = "starting"
    UNHEALTHY = "unhealthy"
    STOPPED = "stopped"
    EXTERNAL = "external"  # port in use, not started by this CLI
    SERVED = "served"  # frontend delivered by the backend (production mode)
    UNAVAILABLE = "unavailable"  # e.g. Docker not running


@dataclass(frozen=True)
class ServiceSpec:
    key: str
    label: str
    group: str
    kind: Kind
    description: str
    port_env: str
    default_port: int
    icon: str
    datastore: Datastore | None = None

    @property
    def has_web_ui(self) -> bool:
        return self.kind is Kind.PROCESS or (self.datastore is not None and self.datastore.web_ui)


PROCESSES: tuple[ServiceSpec, ...] = (
    ServiceSpec("backend", "Backend", "Anwendung", Kind.PROCESS, "FastAPI · API, SSE, Auth", "PORT", 8000, "⚙"),
    ServiceSpec(
        "frontend",
        "Frontend",
        "Anwendung",
        Kind.PROCESS,
        "Vite Dev-Server · Vue 3 / Vuetify",
        "FRONTEND_PORT",
        5173,
        "◈",
    ),
)


class Catalogue:
    """All services: the two application processes plus one container per data store."""

    def __init__(self, datastores: tuple[Datastore, ...]) -> None:
        self.datastores = datastores
        containers = tuple(
            ServiceSpec(
                d.key, d.title, "Datenbanken", Kind.CONTAINER, d.description, d.port_env, d.default_port, d.icon, d
            )
            for d in datastores
        )
        self.services: tuple[ServiceSpec, ...] = (*PROCESSES, *containers)
        self._by_key = {s.key: s for s in self.services}
        self.process_keys = tuple(s.key for s in PROCESSES)
        self.container_keys = tuple(s.key for s in containers)

    def __getitem__(self, key: str) -> ServiceSpec:
        return self._by_key[key]

    def __contains__(self, key: object) -> bool:
        return key in self._by_key

    @property
    def keys(self) -> tuple[str, ...]:
        return tuple(self._by_key)

    def datastore(self, key: str) -> Datastore:
        store = self._by_key[key].datastore
        if store is None:
            raise KeyError(key)
        return store


@dataclass(frozen=True)
class ServiceStatus:
    spec: ServiceSpec
    state: State
    detail: str = ""
    pid: str = ""
    port: int | None = None
    uptime: float | None = None
    url: str = ""

    @property
    def is_up(self) -> bool:
        return self.state in (State.RUNNING, State.STARTING, State.UNHEALTHY, State.SERVED)


STATE_STYLE: dict[State, tuple[str, str]] = {
    State.RUNNING: ("●", "green"),
    State.STARTING: ("◐", "yellow"),
    State.UNHEALTHY: ("●", "red"),
    State.STOPPED: ("○", "grey50"),
    State.EXTERNAL: ("◎", "cyan"),
    State.SERVED: ("●", "green"),
    State.UNAVAILABLE: ("⊘", "grey50"),
}

STATE_LABEL: dict[State, str] = {
    State.RUNNING: "läuft",
    State.STARTING: "startet",
    State.UNHEALTHY: "gestört",
    State.STOPPED: "gestoppt",
    State.EXTERNAL: "extern",
    State.SERVED: "via Backend",
    State.UNAVAILABLE: "nicht verfügbar",
}


def format_uptime(seconds: float | None) -> str:
    if seconds is None:
        return ""
    seconds = int(seconds)
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m {seconds % 60:02d}s"
    if seconds < 86400:
        return f"{seconds // 3600}h {seconds % 3600 // 60:02d}m"
    return f"{seconds // 86400}d {seconds % 86400 // 3600}h"

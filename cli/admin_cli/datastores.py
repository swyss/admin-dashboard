"""Data store registry: one folder per data store below docker/datastores/.

Each folder contains a `compose.yaml` (dedicated container + volumes) and a
`datastore.toml` manifest. The CLI builds its menu, status, setup (secrets,
connection URLs), volume handling and test preparation from the manifests, so
a new data store needs no CLI code changes.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import cast
from urllib.parse import quote

from admin_cli.messages import MessageKey, t

KEY_PATTERN = re.compile(r"^[a-z][a-z0-9-]{1,30}$")
ENV_KEY_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]*$")
PLACEHOLDER = re.compile(r"\{([A-Z][A-Z0-9_]*)\}")
BACKUP_KINDS = ("none", "pg_dump")
MIN_SECRET_LENGTH = 16


class ManifestError(ValueError):
    pass


@dataclass(frozen=True)
class Datastore:
    key: str
    title: str
    icon: str
    description: str
    order: int
    port_env: str
    default_port: int
    volumes: tuple[str, ...]
    compose_file: Path
    backup: str = "none"
    web_ui: bool = False
    secrets: Mapping[str, int] = field(default_factory=dict)
    derived: Mapping[str, str] = field(default_factory=dict)
    test_env: Mapping[str, str] = field(default_factory=dict)
    test_reset: tuple[str, ...] = ()


def load_datastores(directory: Path) -> tuple[Datastore, ...]:
    """Reads all manifests, sorted by `order`. Raises ManifestError on invalid content."""
    if not directory.is_dir():
        raise ManifestError(f"Ordner fehlt: {directory}")
    stores = [_load(manifest) for manifest in sorted(directory.glob("*/datastore.toml"))]
    if not stores:
        raise ManifestError(f"Keine Datenbanken in {directory} definiert")
    return tuple(sorted(stores, key=lambda s: (s.order, s.key)))


def _load(manifest: Path) -> Datastore:
    folder = manifest.parent
    try:
        data = tomllib.loads(manifest.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ManifestError(f"{manifest}: {exc}") from exc

    def need(name: str, kind: type) -> object:
        value = data.get(name)
        if not isinstance(value, kind) or isinstance(value, bool) is not (kind is bool):
            raise ManifestError(f"{manifest}: '{name}' fehlt oder hat den falschen Typ ({kind.__name__})")
        return value

    key = str(need("key", str))
    if key != folder.name or not KEY_PATTERN.match(key):
        raise ManifestError(f"{manifest}: key '{key}' muss dem Ordnernamen entsprechen ({KEY_PATTERN.pattern})")
    compose_file = folder / "compose.yaml"
    if not compose_file.is_file():
        raise ManifestError(f"{folder}: compose.yaml fehlt")

    volumes = data.get("volumes", [])
    if not isinstance(volumes, list) or not all(isinstance(v, str) for v in volumes):
        raise ManifestError(f"{manifest}: 'volumes' muss eine Liste von Namen sein")
    backup = str(data.get("backup", "none"))
    if backup not in BACKUP_KINDS:
        raise ManifestError(f"{manifest}: backup '{backup}' unbekannt ({', '.join(BACKUP_KINDS)})")

    secrets = _table(manifest, data, "secrets")
    for name, length in secrets.items():
        if not isinstance(length, int) or length < MIN_SECRET_LENGTH:
            raise ManifestError(f"{manifest}: Secret {name} {t(MessageKey.INVALID_SECRET_LENGTH)} ≥ {MIN_SECRET_LENGTH}")
    derived = {k: str(v) for k, v in _table(manifest, data, "derived").items()}
    test = data.get("test", {})
    if not isinstance(test, dict):
        raise ManifestError(f"{manifest}: [test] muss eine Tabelle sein")
    test_env = {k: str(v) for k, v in _table(manifest, test, "env").items()}
    reset = test.get("reset", [])
    if not isinstance(reset, list) or not all(isinstance(a, str) for a in reset):
        raise ManifestError(f"{manifest}: test.reset muss eine Liste von Argumenten sein")

    port_env = str(need("port_env", str))
    if not ENV_KEY_PATTERN.match(port_env):
        raise ManifestError(f"{manifest}: port_env '{port_env}' {t(MessageKey.INVALID_PORT_ENV_NAME)}")
    return Datastore(
        key=key,
        title=str(need("title", str)),
        icon=str(data.get("icon", "◇")),
        description=str(data.get("description", "")),
        order=int(data.get("order", 100)),
        port_env=port_env,
        default_port=cast(int, need("default_port", int)),
        volumes=tuple(volumes),
        compose_file=compose_file,
        backup=backup,
        web_ui=bool(data.get("web_ui", False)),
        secrets={k: v for k, v in secrets.items() if isinstance(v, int)},
        derived=derived,
        test_env=test_env,
        test_reset=tuple(reset),
    )


def _table(manifest: Path, data: Mapping[str, object], name: str) -> dict[str, object]:
    table = data.get(name, {})
    if not isinstance(table, dict):
        raise ManifestError(f"{manifest}: [{name}] muss eine Tabelle sein")
    for key in table:
        if not ENV_KEY_PATTERN.match(key):
            raise ManifestError(f"{manifest}: '{key}' {t(MessageKey.INVALID_ENV_VAR_NAME)}")
    return table


def render(template: str, env: Mapping[str, str]) -> str:
    """Replaces {VAR} with the URL-encoded value from env. Missing values raise KeyError."""

    def value(match: re.Match[str]) -> str:
        name = match.group(1)
        if not env.get(name):
            raise KeyError(name)
        return quote(env[name], safe="")

    return PLACEHOLDER.sub(value, template)


def required_secrets(stores: tuple[Datastore, ...]) -> tuple[str, ...]:
    return tuple(name for store in stores for name in store.secrets)

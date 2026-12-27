""".env handling: read, and create from .env.example with generated secrets."""

from __future__ import annotations

import os
import re
import secrets
import shutil
from datetime import datetime
from pathlib import Path

from admin_cli.datastores import Datastore, ManifestError, render

_LINE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$")
SECRET_HINTS = ("PASSWORD", "TOKEN", "SECRET")
URL_PATTERN = re.compile(r"^[a-z][a-z0-9+.-]*://")


def read_env(path: Path) -> dict[str, str]:
    """Minimal dotenv parser (KEY=VALUE, comments, optional quotes)."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("#"):
            continue
        match = _LINE.match(line)
        if match:
            key, value = match.groups()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
                value = value[1:-1]
            values[key] = value
    return values


def _url_with_credentials(value: str) -> bool:
    if not URL_PATTERN.match(value):
        return False
    authority = value.split("://", 1)[1].split("/", 1)[0]
    return "@" in authority


def is_secret(key: str, value: str = "") -> bool:
    return any(h in key for h in SECRET_HINTS) or _url_with_credentials(value)


def mask(key: str, value: str) -> str:
    if not value or not is_secret(key, value):
        return value
    if _url_with_credentials(value):
        return re.sub(r"(//[^:/@]*:)[^@]+@", r"\1••••••@", value)
    return "••••••" + value[-2:] if len(value) > 6 else "••••••"


def _token(length: int) -> str:
    return secrets.token_urlsafe(length)[:length]


def generate_values(stores: tuple[Datastore, ...], current: dict[str, str] | None = None) -> dict[str, str]:
    """Random secrets and derived connection values for all data stores.

    Names and ports come from `current` (the template); every manifest's
    [secrets] are generated, then its [derived] templates are rendered.
    """
    values = {"ADMIN_PASSWORD": _token(16), "VIEWER_PASSWORD": _token(16), "SETTINGS_SECRET_KEY": _token(48)}
    for store in stores:
        values.update({name: _token(length) for name, length in store.secrets.items()})
    merged = {**(current or {}), **values}
    for store in stores:
        merged.setdefault(store.port_env, str(store.default_port))
        if not merged[store.port_env]:
            merged[store.port_env] = str(store.default_port)
        for name, template in store.derived.items():
            try:
                values[name] = merged[name] = render(template, merged)
            except KeyError as exc:
                raise ManifestError(f"{store.key}: {name} braucht {exc.args[0]} in .env.example") from exc
    return values


def environment_for_tests(stores: tuple[Datastore, ...], env: dict[str, str]) -> dict[str, str]:
    """TEST_* variables of all manifests, rendered from the current .env."""
    result = {}
    for store in stores:
        for name, template in store.test_env.items():
            try:
                result[name] = render(template, {store.port_env: str(store.default_port), **env})
            except KeyError as exc:
                raise ManifestError(f"{store.key}: {name} braucht {exc.args[0]} in .env") from exc
    return result


def write_env(example: Path, target: Path, stores: tuple[Datastore, ...]) -> tuple[dict[str, str], Path | None]:
    """Creates `target` from the template. An existing file is backed up first.

    Secrets and connection values are generated anew; all other settings of the
    existing file (repositories, integrations, ports, ...) are kept.

    Returns the generated values and the backup path (if any).
    """
    template = example.read_text(encoding="utf-8")
    defaults = read_env(example)
    existing = read_env(target)
    # Empty values never override a default of the template
    own = {key: value for key, value in existing.items() if value}
    values = generate_values(stores, {**defaults, **own})
    backup: Path | None = None
    if target.exists():
        backup = target.with_name(f".env.bak-{datetime.now():%Y%m%d-%H%M%S}")
        shutil.copy2(target, backup)
        if os.name != "nt":
            backup.chmod(0o600)

    # Original lines of the existing file keep their quoting
    raw = {}
    if existing:
        for line in target.read_text(encoding="utf-8").splitlines():
            match = _LINE.match(line)
            if match and not line.lstrip().startswith("#") and own.get(match.group(1)):
                raw[match.group(1)] = line.strip()

    lines = []
    written = set()
    for line in template.splitlines():
        match = _LINE.match(line)
        if match and not line.lstrip().startswith("#"):
            key = match.group(1)
            written.add(key)
            line = f"{key}={values[key]}" if key in values else raw.get(key, line)
        lines.append(line)
    additional = [line for key, line in raw.items() if key not in written and key not in values]
    if additional:
        lines += ["", "# --- Additional settings (kept from the previous .env)", *additional]

    tmp = target.with_suffix(".tmp")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if os.name != "nt":
        tmp.chmod(0o600)  # secrets: owner only
    tmp.replace(target)
    return values, backup

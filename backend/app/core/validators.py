"""Pure validation of configuration values, shared by the settings and the services."""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

_BRANCH = re.compile(r"^(?!-)(?!/)(?!.*\.\.)(?!.*//)(?!.*\.lock$)(?!.*/$)[A-Za-z0-9._/-]{1,100}$")
SCP_REMOTE = re.compile(r"^[A-Za-z0-9._-]+@[A-Za-z0-9.-]+:(?!/)[A-Za-z0-9._~/-]+$")
_HOSTNAME = re.compile(
    r"^(?=.{1,253}$)([A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?)(\.[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*$"
)
_TARGET = re.compile(r"^\s*(?P<name>[^=]{1,40})=\s*(?P<host>\[[0-9A-Fa-f:.]+\]|[^:\s]+):(?P<port>\d{1,5})\s*$")


# -----------------------------------------------------------------------------
# Git
# -----------------------------------------------------------------------------
def validate_branch(name: str) -> str:
    if not _BRANCH.match(name):
        raise ValueError(f"Invalid branch name {name!r}")
    return name


def validate_remote(url: str, *, allow_local: bool = False) -> str:
    """https://host/path, ssh://user@host/path or user@host:path (file paths only for tests)."""
    if not url or url.startswith("-") or any(c.isspace() or ord(c) < 32 for c in url):
        raise ValueError("Invalid repository URL")
    if SCP_REMOTE.match(url):
        return url
    parts = urlsplit(url)
    if parts.scheme == "https":
        if not parts.hostname or "@" in parts.netloc:
            raise ValueError("Repository URL must not contain credentials (use the *_REPO_TOKEN setting)")
        return url
    if parts.scheme == "ssh" and parts.hostname:
        return url
    if allow_local and (parts.scheme == "file" or Path(url).is_absolute()):
        return url
    raise ValueError("Repository URL must use https:// or ssh (git@host:path)")


# -----------------------------------------------------------------------------
# Network
# -----------------------------------------------------------------------------
@dataclass(frozen=True)
class ProbeTarget:
    name: str
    host: str
    port: int


def parse_target(value: str) -> ProbeTarget:
    """`Name=host:port` or `Name=[ipv6]:port`. Raises ValueError."""
    match = _TARGET.match(value)
    if not match:
        raise ValueError(f"Invalid network target {value!r} (expected Name=host:port)")
    host = match["host"].strip("[]")
    port = int(match["port"])
    if not 1 <= port <= 65535:
        raise ValueError(f"Invalid port in network target {value!r}")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        if not _HOSTNAME.match(host):
            raise ValueError(f"Invalid host in network target {value!r}") from None
    return ProbeTarget(match["name"].strip(), host, port)

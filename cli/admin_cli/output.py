"""Shared terminal output: console, log lines and tables (commands and menu)."""

from __future__ import annotations

import io
import os
import sys
from collections.abc import Mapping, Sequence

from rich.console import Console
from rich.table import Table
from rich.text import Text

from admin_cli.checks import Check
from admin_cli.envfile import mask
from admin_cli.orchestrator import LogLevel
from admin_cli.services import STATE_LABEL, STATE_STYLE, ServiceStatus, format_uptime

LOG_STYLE: dict[LogLevel, tuple[str, str]] = {
    "info": ("•", "cyan"),
    "success": ("✔", "green"),
    "warning": ("▲", "yellow"),
    "error": ("✖", "red"),
}
CHECK_STYLE = {"ok": "green", "warn": "yellow", "error": "red"}


def make_console() -> Console:
    """Console for commands and menu.

    mintty (Git Bash, MSYS2) connects Windows programs through pipes: colors
    are kept when a terminal type is announced (TERM) or explicitly requested.
    Piped output on Windows uses the ANSI code page, which lacks the status
    symbols: they are replaced there, and pipes of terminals get UTF-8.
    """
    piped_terminal = not sys.stdout.isatty() and bool(os.environ.get("TERM") or os.environ.get("MSYSTEM"))
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper) and not stream.isatty():
            stream.reconfigure(encoding="utf-8" if piped_terminal else None, errors="replace")
    force = True if piped_terminal or os.environ.get("FORCE_COLOR") else None
    return Console(highlight=False, force_terminal=force)


def log_line(console: Console, level: LogLevel, message: str) -> None:
    icon, color = LOG_STYLE[level]
    console.print(Text.assemble((f"{icon} ", color), message))


def status_table(statuses: Sequence[ServiceStatus], *, numbered: Mapping[str, str] | None = None) -> Table:
    """Service overview; `numbered` maps service keys to menu keys (first column)."""
    table = Table(header_style="bold", box=None, pad_edge=False, padding=(0, 2, 0, 0))
    if numbered is not None:
        table.add_column("", style="bold cyan", justify="right")
    for column in ("Dienst", "Status", "Details", "Port", "Laufzeit"):
        table.add_column(column, overflow="ellipsis", no_wrap=True)
    for s in statuses:
        symbol, color = STATE_STYLE[s.state]
        row: list[str | Text] = [
            s.spec.label,
            Text.assemble((f"{symbol} ", color), (STATE_LABEL[s.state], color)),
            Text(s.detail, style="dim"),
            str(s.port or ""),
            format_uptime(s.uptime),
        ]
        if numbered is not None:
            row.insert(0, numbered.get(s.spec.key, ""))
        table.add_row(*row)
    return table


def checks_table(checks: Sequence[Check]) -> Table:
    table = Table(header_style="bold", box=None, pad_edge=False, padding=(0, 2, 0, 0))
    for column in ("Prüfung", "Ergebnis", "Gefunden", "Hinweis"):
        table.add_column(column)
    for c in checks:
        table.add_row(c.name, Text(c.level, style=CHECK_STYLE[c.level]), c.found, Text(c.hint, style="dim"))
    return table


def env_table(env: Mapping[str, str], *, reveal: bool = False) -> Table:
    table = Table(header_style="bold", box=None, pad_edge=False, padding=(0, 2, 0, 0))
    table.add_column("Variable")
    table.add_column("Wert", overflow="fold")
    for key, value in env.items():
        shown = value if reveal else mask(key, value)
        table.add_row(key, Text(shown or "–", style="" if value else "dim"))
    return table

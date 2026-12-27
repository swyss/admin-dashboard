"""Menu-driven control center: numbered menus, one action at a time.

The menu only controls services; closing it (q, Ctrl+C, closing the window)
never stops anything. It needs no full-screen terminal and therefore also
works in mintty (Git Bash, MSYS2) and IDE consoles.
"""

from __future__ import annotations

import contextlib
import functools
import time
import webbrowser
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from rich.console import Console, Group
from rich.padding import Padding
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

from admin_cli import __version__
from admin_cli.checks import prerequisites
from admin_cli.datastores import ManifestError
from admin_cli.docker import BackupFile, DockerError
from admin_cli.envfile import read_env, write_env
from admin_cli.messages import MessageKey, t
from admin_cli.orchestrator import LogLevel, OperationError, Orchestrator, TestSuite
from admin_cli.output import checks_table, env_table, log_line, status_table
from admin_cli.procs import tail
from admin_cli.services import Kind, ServiceSpec, ServiceStatus

Ask = Callable[[str], str]
ACTION_ERRORS = (OperationError, DockerError, ManifestError, OSError)


class _Back(Exception):
    """Return to the previous menu."""


@dataclass(frozen=True)
class Item:
    key: str
    label: str
    action: Callable[[], None]
    hint: str = ""
    pause: bool = True  # False for items that open a submenu


class ControlMenu:
    def __init__(self, orch: Orchestrator, console: Console, ask: Ask | None = None) -> None:
        self.orch = orch
        self.console = console
        self._ask = ask if ask is not None else (lambda prompt: console.input(prompt))
        orch.log = self._log

    # -------------------------------------------------------------------------
    # Main loop
    # -------------------------------------------------------------------------
    def run(self) -> list[ServiceStatus]:
        """Runs until the user quits; returns the last known statuses."""
        statuses = self.orch.status()
        if running := [s.spec.label for s in statuses if s.is_up]:
            self._log("info", f"{t(MessageKey.RUNNING_SERVICES)}: {', '.join(running)}")
        while True:
            statuses = self.orch.status()
            items = self._main_items(statuses)
            self._clear()
            self._header(statuses)
            self.console.print(status_table(statuses, numbered=self._service_numbers()))
            self.console.print()
            self._print_main_menu(items)
            try:
                choice = self._prompt()
            except (EOFError, KeyboardInterrupt):
                return statuses
            if choice in ("q", "quit", "exit"):
                return statuses
            item = next((i for i in items if i.key == choice), None)
            if item is None:
                continue  # unknown input: just redraw
            self._execute(item)

    def _main_items(self, statuses: Sequence[ServiceStatus]) -> list[Item]:
        items = [
            Item("1", t(MessageKey.START_ALL_DEV), lambda: self.orch.start_all("dev"), t(MessageKey.HINT_START_DEV)),
            Item("2", t(MessageKey.START_ALL_PROD), lambda: self.orch.start_all("prod"), t(MessageKey.HINT_START_PROD)),
            Item("3", t(MessageKey.STOP_ALL), self._stop_all, t(MessageKey.HINT_STOP_ALL)),
            Item(
                "4",
                t(MessageKey.STOP_ALL_NO_CONTAINERS),
                lambda: self.orch.stop_all(include_containers=False),
                t(MessageKey.HINT_STOP_NO_CONTAINERS),
            ),
        ]
        for key, spec in zip(self._service_numbers().values(), self.orch.catalogue.services, strict=True):
            items.append(Item(key, spec.label, functools.partial(self._service_menu, spec), pause=False))
        items += [
            Item("o", t(MessageKey.OPEN_APP), self._open_app),
            Item("l", t(MessageKey.LOGS), self._logs_menu, pause=False),
            Item("d", "Daten & Backups", self._data_menu, pause=False),
            Item("c", "Diagnose", self._diagnose),
            Item("k", "Konfiguration", self._config_menu, pause=False),
            Item("t", t(MessageKey.TESTS), self._tests_menu, pause=False),
            Item("w", "Werkzeuge", self._tools_menu, pause=False),
        ]
        return items

    def _service_numbers(self) -> dict[str, str]:
        return {spec.key: str(i) for i, spec in enumerate(self.orch.catalogue.services, start=5)}

    def _print_main_menu(self, items: Sequence[Item]) -> None:
        by_key = {i.key: i for i in items}
        numbers = list(self._service_numbers().values())
        self.console.print(Text(f"  {numbers[0]}–{numbers[-1]}  Dienst wählen: starten, stoppen, Logs", style="dim"))
        self.console.print()
        grid = Table.grid(padding=(0, 6))
        grid.add_column()
        grid.add_column()
        grid.add_row(
            self._group("System", [by_key[k] for k in "1234"]),
            self._group("Werkzeuge", [by_key[k] for k in "oldcktw"]),
        )
        self.console.print(grid)
        self.console.print()
        self.console.print(
            Text.assemble(("  q  ", "bold cyan"), "Menü schliessen", (" · Dienste laufen weiter", "dim"))
        )

    @staticmethod
    def _group(title: str, items: Sequence[Item]) -> Group:
        lines = [Text(title, style="bold")]
        for item in items:
            line = Text.assemble((f"{item.key:>2}  ", "bold cyan"), item.label)
            if item.hint:
                line.append(f"  {item.hint}", style="dim")
            lines.append(line)
        return Group(*lines)

    def _header(self, statuses: Sequence[ServiceStatus]) -> None:
        up = sum(1 for s in statuses if s.is_up)
        title = Text.assemble(("Modular Admin", "bold"), ("  Control Center ", ""), (f"v{__version__}", "dim"))
        info = Text(f"{up}/{len(statuses)} Dienste aktiv", style="dim")
        if any(s.spec.key in ("backend", "frontend") and s.is_up for s in statuses):
            info.append(f" · {self.orch.app_url()}", style="cyan")
        self.console.print(Rule(title, align="left", style="grey50"))
        self.console.print(Padding(info, (0, 0, 1, 0)))

    # -------------------------------------------------------------------------
    # Service
    # -------------------------------------------------------------------------
    def _service_menu(self, spec: ServiceSpec) -> None:
        while True:
            status = next(s for s in self.orch.status() if s.spec.key == spec.key)
            self._clear()
            self._title(spec.label, spec.description)
            self.console.print(status_table([status]))
            self.console.print()
            items = [
                Item("1", t(MessageKey.SERVICE_START), lambda: self.orch.start(spec.key)),
                Item("2", t(MessageKey.SERVICE_STOP), lambda: self.orch.stop(spec.key)),
                Item("3", t(MessageKey.SERVICE_RESTART), lambda: self.orch.restart(spec.key)),
                Item("4", "Log anzeigen (letzte 40 Zeilen)", lambda: self._show_log(spec.key, 40)),
            ]
            if spec.kind is Kind.PROCESS:
                items.append(Item("5", "Log live verfolgen", lambda: self._follow_log(spec.key), "Ctrl+C beendet"))
            if spec.key == "backend":
                items.append(
                    Item("6", "Starten · Produktion", lambda: self.orch.start("backend", backend_mode="static"))
                )
            if spec.has_web_ui and status.is_up:
                url = status.url or self.orch.app_url()
                items.append(Item("o", "Im Browser öffnen", functools.partial(self._open, url)))
            if not self._submenu(items):
                return

    # -------------------------------------------------------------------------
    # Logs
    # -------------------------------------------------------------------------
    def _logs_menu(self) -> None:
        services = self.orch.catalogue.services
        self._clear()
        self._title("Logs", "Dienst wählen")
        key = self._choose([s.label for s in services])
        if key is None:
            raise _Back
        spec = services[key]
        if spec.kind is Kind.PROCESS:
            self._follow_log(spec.key)
        else:
            self._show_log(spec.key, 80)
            self._pause()

    def _show_log(self, key: str, lines: int) -> None:
        if self.orch.catalogue[key].kind is Kind.CONTAINER:
            content = self.orch.docker.logs(key, lines)
        else:
            content = tail(self.orch.paths.log_file(key), lines)
        self.console.print(Rule(f"Log · {self.orch.catalogue[key].label}", style="grey50"))
        for line in content or ["(leer)"]:
            self.console.print(line, markup=False, highlight=False)

    def _follow_log(self, key: str) -> None:
        path = self.orch.paths.log_file(key)
        self._show_log(key, 30)
        self.console.print(Text("Live · Ctrl+C beendet die Anzeige (der Dienst läuft weiter)", style="dim"))
        offset = path.stat().st_size if path.exists() else 0
        try:
            while True:
                time.sleep(0.5)
                if path.exists() and path.stat().st_size > offset:
                    with path.open("rb") as handle:
                        handle.seek(offset)
                        chunk = handle.read()
                    offset += len(chunk)
                    for line in chunk.decode("utf-8", errors="replace").splitlines():
                        self.console.print(line, markup=False, highlight=False)
        except KeyboardInterrupt:
            self.console.print()

    # -------------------------------------------------------------------------
    # Data & backups
    # -------------------------------------------------------------------------
    def _data_menu(self) -> None:
        docker = self.orch.docker
        while True:
            self._clear()
            self._title("Daten & Backups", "Docker-Volumes der Datenbank-Container und Backups in backups/")
            backups: list[BackupFile] = []
            try:
                volumes = docker.volumes()
                backups = docker.backups()
                table = Table(header_style="bold", box=None, pad_edge=False, padding=(0, 2, 0, 0))
                for column in ("Volume", "Datenbank", "Vorhanden", "Grösse"):
                    table.add_column(column)
                for v in volumes:
                    table.add_row(v.name, self.orch.catalogue[v.service].label, "ja" if v.exists else "nein", v.size)
                self.console.print(table)
            except DockerError as exc:
                self._log("warning", f"Volumes nicht lesbar: {exc}")
            self.console.print()
            self.console.print(Text("Backups", style="bold"))
            for i, b in enumerate(backups[:10], start=1):
                self.console.print(
                    f"  {i:>2}  {b.path.name}  [dim]{b.size / 1024:.1f} KB · {b.created:%Y-%m-%d %H:%M}[/]"
                )
            if not backups:
                self.console.print(Text("  keine", style="dim"))
            self.console.print()
            items = [
                Item("1", "Backup erstellen", self._backup),
                Item("2", "Backup wiederherstellen", functools.partial(self._restore, backups[:10])),
                Item("3", "Daten einer Datenbank zurücksetzen", self._reset, "löscht die Volumes"),
            ]
            if not self._submenu(items):
                return

    def _backup(self) -> None:
        capable = self.orch.docker.backup_capable()
        if not capable:
            self._log("warning", t(MessageKey.NO_BACKUP_CAPABLE_DB))
            return
        index = 0 if len(capable) == 1 else self._choose([self.orch.catalogue[k].label for k in capable])
        if index is None:
            return
        path = self.orch.docker.backup(capable[index])
        self._log("success", f"Backup erstellt: {path.relative_to(self.orch.paths.root)}")

    def _restore(self, backups: Sequence[BackupFile]) -> None:
        files: list[Path] = [b.path for b in backups]
        if not files:
            self._log("warning", "Keine Backups vorhanden")
            return
        index = self._choose([f.name for f in files])
        if index is None:
            return
        path = files[index]
        if self._confirm(f"{path.name} wiederherstellen? Aktuelle Daten werden überschrieben."):
            self.orch.docker.restore(path.parent.name, path)
            self._log("success", f"Wiederhergestellt: {path.name}")

    def _reset(self) -> None:
        keys = list(self.orch.catalogue.container_keys)
        index = self._choose([self.orch.catalogue[k].label for k in keys])
        if index is None:
            return
        key = keys[index]
        answer = self._ask_text(
            f"Alle Daten von {self.orch.catalogue[key].label} löschen? Zur Bestätigung »{key}« eingeben"
        )
        if answer != key:
            self._log("info", "Abgebrochen")
            return
        removed = self.orch.docker.reset_volumes(key)
        self._log("warning", f"Volumes entfernt: {', '.join(removed) or 'keine'}")

    # -------------------------------------------------------------------------
    # Diagnose, configuration, tests, tools
    # -------------------------------------------------------------------------
    def _diagnose(self) -> None:
        self._title("Diagnose", "Installation und Voraussetzungen")
        with self.console.status("Prüfe …"):
            checks = prerequisites(self.orch.paths, self.orch.datastores, self.orch.docker)
        self.console.print(checks_table(checks))

    def _config_menu(self) -> None:
        reveal = False
        while True:
            env = read_env(self.orch.paths.env_file)
            self._clear()
            self._title(
                "Konfiguration", f"{self.orch.paths.env_file} · Änderungen im Editor, danach Dienste neu starten"
            )
            if env:

                def secret(key: str, values: dict[str, str] = env) -> str:
                    return values.get(key, "") if reveal else "••••••"

                self.console.print(
                    Text.assemble(
                        ("Login  ", "bold"),
                        f"{env.get('ADMIN_USERNAME', 'admin')} / {secret('ADMIN_PASSWORD')}",
                        ("  (Administrator)   ", "dim"),
                        f"{env.get('VIEWER_USERNAME', 'viewer')} / {secret('VIEWER_PASSWORD')}",
                        ("  (nur Lesen)", "dim"),
                    )
                )
                self.console.print()
                self.console.print(env_table(env, reveal=reveal))
            else:
                self._log("warning", ".env fehlt: Eintrag 1 erzeugt sie")
            self.console.print()

            def toggle() -> None:
                nonlocal reveal
                reveal = not reveal
                raise _Back  # redraw without "Enter" pause

            items = [
                Item("1", ".env erzeugen" if not env else ".env neu erzeugen (mit Sicherung)", self._create_env),
                Item("2", "Geheimnisse ausblenden" if reveal else "Geheimnisse anzeigen", toggle),
            ]
            if not self._submenu(items):
                return

    def _create_env(self) -> None:
        paths = self.orch.paths
        if paths.env_file.exists() and not self._confirm(
            ".env ersetzen? Bestehende Volumes verwenden weiterhin die alten Passwörter."
        ):
            return
        values, backup = write_env(paths.env_example, paths.env_file, self.orch.datastores)
        if backup:
            self._log("info", f"Sicherung: {backup.name}")
        self._log("success", f".env erzeugt ({', '.join(d.title for d in self.orch.datastores)})")
        self._log("info", f"Login: admin / {values['ADMIN_PASSWORD']}  ·  viewer / {values['VIEWER_PASSWORD']}")

    def _tests_menu(self) -> None:
        def run(suites: list[TestSuite]) -> Callable[[], None]:
            return lambda: self.orch.run_tests(self._sink, suites)

        self._clear()
        self._title("Tests", "laufen gegen eigene Test-Datenbanken in den Containern, nie gegen Anwendungsdaten")
        self._submenu(
            [
                Item("1", "Backend + Control Center", run(["python"]), "pytest"),
                Item("2", "Frontend", run(["unit"]), "Vitest"),
                Item("3", "End-to-End", run(["e2e"]), "Playwright, App vorher stoppen"),
                Item("4", "Alle", run(["python", "unit", "e2e"])),
            ],
            once=True,
        )

    def _tools_menu(self) -> None:
        self._clear()
        self._title("Werkzeuge", "")
        self._submenu(
            [
                Item("1", "Frontend bauen", lambda: self.orch.build_frontend(self._sink), "für den Produktionsmodus"),
                Item("2", "API-Typen erzeugen", lambda: self.orch.generate_api(self._sink), "nach Backend-Änderungen"),
                Item("3", "Alle Datenbank-Container starten", self._start_containers),
                Item("4", "Alle Datenbank-Container stoppen", self._stop_containers),
            ],
            once=True,
        )

    def _start_containers(self) -> None:
        self.orch.start_containers(list(self.orch.catalogue.container_keys))

    def _stop_containers(self) -> None:
        self.orch.stop_containers(list(self.orch.catalogue.container_keys))

    # -------------------------------------------------------------------------
    # System actions
    # -------------------------------------------------------------------------
    def _stop_all(self) -> None:
        if self._confirm("Alle Dienste und Datenbank-Container stoppen? Die Daten bleiben erhalten."):
            self.orch.stop_all()

    def _open_app(self) -> None:
        if not any(s.spec.key in ("backend", "frontend") and s.is_up for s in self.orch.status()):
            self._log("warning", t(MessageKey.APP_NOT_RUNNING))
            return
        self._open(self.orch.app_url())

    def _open(self, url: str) -> None:
        self._log("info", f"Öffne {url}")
        webbrowser.open(url)

    # -------------------------------------------------------------------------
    # Building blocks
    # -------------------------------------------------------------------------
    def _submenu(self, items: Sequence[Item], *, once: bool = False) -> bool:
        """Shows items plus "0 Zurück"; returns False when the user goes back."""
        for item in items:
            line = Text.assemble((f"{item.key:>3}  ", "bold cyan"), item.label)
            if item.hint:
                line.append(f"  {item.hint}", style="dim")
            self.console.print(line)
        self.console.print(Text.assemble(("  0  ", "bold cyan"), ("Zurück", "dim")))
        try:
            choice = self._prompt()
        except (EOFError, KeyboardInterrupt):
            return False
        if choice in ("0", "", "b", "q"):
            return False
        chosen = next((i for i in items if i.key == choice), None)
        if chosen is not None:
            self._execute(chosen)
        return not once

    def _execute(self, item: Item) -> None:
        self.console.print()
        try:
            item.action()
        except _Back:
            return
        except ACTION_ERRORS as exc:
            self._log("error", str(exc))
        except KeyboardInterrupt:
            self._log("warning", "Abgebrochen")
        if item.pause:
            self._pause()

    def _choose(self, options: Sequence[str]) -> int | None:
        for i, option in enumerate(options, start=1):
            self.console.print(Text.assemble((f"{i:>3}  ", "bold cyan"), option))
        self.console.print(Text.assemble(("  0  ", "bold cyan"), ("Zurück", "dim")))
        try:
            choice = self._prompt()
        except (EOFError, KeyboardInterrupt):
            return None
        if choice.isdigit() and 1 <= int(choice) <= len(options):
            return int(choice) - 1
        return None

    def _confirm(self, question: str) -> bool:
        try:
            answer = self._ask(f"[yellow]?[/] {question} [dim]\\[j/N][/] ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return False
        return answer in ("j", "ja", "y", "yes")

    def _ask_text(self, question: str) -> str:
        try:
            return self._ask(f"[yellow]?[/] {question}: ").strip()
        except (EOFError, KeyboardInterrupt):
            return ""

    def _prompt(self) -> str:
        self.console.print()
        return self._ask("[bold cyan]›[/] Auswahl: ").strip().lower()

    def _pause(self) -> None:
        with contextlib.suppress(EOFError, KeyboardInterrupt):
            self._ask("[dim]Enter: zurück zum Menü[/] ")

    def _title(self, title: str, subtitle: str) -> None:
        self.console.print(Rule(Text(title, style="bold"), align="left", style="grey50"))
        if subtitle:
            self.console.print(Text(subtitle, style="dim"))
        self.console.print()

    def _clear(self) -> None:
        if self.console.is_terminal:
            self.console.clear()

    def _sink(self, line: str) -> None:
        self.console.print(line, markup=False, highlight=False)

    def _log(self, level: LogLevel, message: str) -> None:
        log_line(self.console, level, message)

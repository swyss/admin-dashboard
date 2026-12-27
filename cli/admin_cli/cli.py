"""Entry point: menu (no command) or single commands for scripts and CI."""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Sequence

from admin_cli import __version__
from admin_cli.checks import prerequisites
from admin_cli.datastores import ManifestError
from admin_cli.docker import DockerError
from admin_cli.envfile import write_env
from admin_cli.orchestrator import TEST_SUITES, LogLevel, OperationError, Orchestrator, Profile, TestSuite
from admin_cli.output import checks_table, log_line, make_console, status_table
from admin_cli.paths import ProjectPaths
from admin_cli.procs import tail
from admin_cli.scaffold import ScaffoldError, create_module
from admin_cli.services import Catalogue, Kind

console = make_console()


def _log(level: LogLevel, message: str) -> None:
    log_line(console, level, message)


def build_parser(catalogue: Catalogue) -> argparse.ArgumentParser:
    services = list(catalogue.keys)
    targets = ["all", "app", "db", *services]
    parser = argparse.ArgumentParser(
        prog="python admin.py",
        description="Modular Admin Control Center. Ohne Befehl öffnet sich das Menü.",
        epilog="Dokumentation: README.md und docs/",
    )
    parser.add_argument("--version", action="version", version=f"Modular Admin {__version__}")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("menu", help="Menü (Standard ohne Befehl)")
    sub.add_parser("status", help="Status aller Dienste")

    start = sub.add_parser("start", help="Dienste starten")
    start.add_argument("target", choices=targets, nargs="?", default="all")
    start.add_argument("--prod", action="store_true", help="Produktionsmodus (Frontend-Build über Backend)")

    stop = sub.add_parser("stop", help="Dienste stoppen")
    stop.add_argument("target", choices=targets, nargs="?", default="all")

    restart = sub.add_parser("restart", help="Dienst neu starten")
    restart.add_argument("target", choices=services)

    logs = sub.add_parser("logs", help="Logs anzeigen")
    logs.add_argument("target", choices=services)
    logs.add_argument("-n", "--lines", type=int, default=100)
    logs.add_argument("-f", "--follow", action="store_true", help="Prozess-Logs live verfolgen")

    setup = sub.add_parser("setup", help=".env mit zufälligen Passwörtern für alle Datenbank-Container erzeugen")
    setup.add_argument("--force", action="store_true", help="bestehende .env ersetzen (mit Sicherung)")

    test = sub.add_parser("test", help="Tests gegen die Test-Datenbanken der Container")
    test.add_argument("suite", choices=["all", *TEST_SUITES], nargs="?", default="all")

    sub.add_parser("doctor", help="Installation und Voraussetzungen prüfen")
    sub.add_parser("build", help="Frontend bauen (Produktion)")
    sub.add_parser("api", help="OpenAPI-Schema exportieren und TypeScript-Typen erzeugen")

    user = sub.add_parser("user", help="Benutzer auflisten oder Passwort setzen (Notfall ohne Weboberfläche)")
    user_sub = user.add_subparsers(dest="user_command", required=True)
    user_sub.add_parser("list", help="Benutzer auflisten")
    password = user_sub.add_parser("password", help="Passwort setzen; legt den Benutzer bei Bedarf an")
    password.add_argument("username")
    password.add_argument("--admin", action="store_true", help="zusätzlich Rolle Administrator und aktiv setzen")

    module = sub.add_parser("module", help="Frontend-Module verwalten")
    module_sub = module.add_subparsers(dest="module_command", required=True)
    new = module_sub.add_parser("new", help="neues Frontend-Modul anlegen und registrieren")
    new.add_argument("id", help="z.B. reports (Kleinbuchstaben, Ziffern, Bindestriche)")
    new.add_argument("--icon", default="mdi-puzzle-outline", help="Material Design Icon, z.B. mdi-file-chart")
    new.add_argument("--order", type=int, help="Position in der Navigation")
    return parser


def run_command(args: argparse.Namespace, orch: Orchestrator) -> int:
    command = args.command
    try:
        if command == "status":
            console.print(status_table(orch.status()))
        elif command == "start":
            profile: Profile = "prod" if args.prod else "dev"
            if args.target == "all":
                orch.start_all(profile)
            elif args.target == "app":
                orch.start_backend("static" if args.prod else "dev")
                if not args.prod:
                    orch.start_frontend()
            elif args.target == "db":
                orch.start_containers(list(orch.catalogue.container_keys))
            else:
                orch.start(args.target, backend_mode="static" if args.prod else "dev")
            console.print(status_table(orch.status()))
        elif command == "stop":
            if args.target == "all":
                orch.stop_all()
            elif args.target == "app":
                orch.stop_all(include_containers=False)
            elif args.target == "db":
                orch.stop_containers(list(orch.catalogue.container_keys))
            else:
                orch.stop(args.target)
        elif command == "restart":
            orch.restart(args.target)
        elif command == "logs":
            return _logs(orch, args.target, args.lines, args.follow)
        elif command == "setup":
            if orch.paths.env_file.exists() and not args.force:
                _log("warning", ".env existiert bereits (mit --force ersetzen)")
                return 1
            values, backup = write_env(orch.paths.env_example, orch.paths.env_file, orch.datastores)
            if backup:
                _log("info", f"Sicherung: {backup.name}")
                _log("warning", "Bestehende Volumes nutzen noch die alten Passwörter (ggf. Daten zurücksetzen)")
            _log("success", f".env erzeugt ({', '.join(d.title for d in orch.datastores)})")
            _log("info", f"Login: admin / {values['ADMIN_PASSWORD']}  ·  viewer / {values['VIEWER_PASSWORD']}")
        elif command == "doctor":
            checks = prerequisites(orch.paths, orch.datastores, orch.docker)
            console.print(checks_table(checks))
            return 1 if any(c.level == "error" for c in checks) else 0
        elif command == "test":
            suites: list[TestSuite] = list(TEST_SUITES) if args.suite == "all" else [args.suite]
            orch.run_tests(lambda line: console.print(line, markup=False), suites)
        elif command == "build":
            orch.build_frontend(console.print)
        elif command == "api":
            orch.generate_api(console.print)
        elif command == "user":
            return orch.manage_users(
                ["list"]
                if args.user_command == "list"
                else ["set-password", args.username, *(["--admin"] if args.admin else [])]
            )
        elif command == "module":
            created = create_module(orch.paths, args.id, args.icon, args.order)
            _log("success", f"Modul angelegt: {created.folder.relative_to(orch.paths.root)} ({created.package})")
            _log("info", "Danach: pnpm install (neue Workspace-Abhängigkeit), dann python admin.py restart frontend")
    except (OperationError, DockerError, ManifestError, ScaffoldError) as exc:
        _log("error", str(exc))
        return 1
    return 0


def _logs(orch: Orchestrator, key: str, lines: int, follow: bool) -> int:
    if orch.catalogue[key].kind is Kind.CONTAINER:
        for line in orch.docker.logs(key, lines):
            console.print(line, markup=False)
        return 0
    path = orch.paths.log_file(key)
    for line in tail(path, lines):
        console.print(line, markup=False)
    if not follow:
        return 0
    offset = path.stat().st_size if path.exists() else 0
    try:
        while True:  # Ctrl+C ends following, the service keeps running
            time.sleep(0.5)
            if path.exists() and path.stat().st_size > offset:
                with path.open("rb") as handle:
                    handle.seek(offset)
                    chunk = handle.read()
                offset += len(chunk)
                sys.stdout.write(chunk.decode("utf-8", errors="replace"))
                sys.stdout.flush()
    except KeyboardInterrupt:
        return 0


def main(argv: Sequence[str] | None = None) -> int:
    try:
        paths = ProjectPaths.discover()
        orch = Orchestrator(paths, log=_log)
    except (FileNotFoundError, ManifestError) as exc:
        _log("error", str(exc))
        return 2
    args = build_parser(orch.catalogue).parse_args(argv)

    if args.command in (None, "menu"):
        from admin_cli.menu import ControlMenu

        statuses = ControlMenu(orch, console).run()
        running = [s.spec.label for s in statuses if s.is_up]
        console.print()
        if running:
            _log("success", f"Menü geschlossen. Weiterhin aktiv: {', '.join(running)}")
            console.print("  Wieder öffnen: python admin.py · Stoppen: python admin.py stop", style="dim")
        else:
            console.print("Menü geschlossen. Keine Dienste aktiv.", style="dim")
        return 0
    return run_command(args, orch)

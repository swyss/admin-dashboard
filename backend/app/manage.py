"""User administration from the command line (recovery without the web UI).

    python -m app.manage list
    python -m app.manage set-password <username> [--admin]

The password is read interactively (getpass) or from stdin when it is not a
terminal. Uses DATABASE_URL from .env; all sessions of the user are revoked.
"""

from __future__ import annotations

import argparse
import getpass
import re
import sys

import redis

from app.core.config import Settings
from app.core.errors import AppError, DatastoreUnavailableError
from app.core.sessions import RedisSessionStore
from app.models.auth import MIN_PASSWORD_LENGTH, USERNAME_PATTERN, Role, UserCreate, UserUpdate
from app.services.db import Database
from app.services.users import UserSeed, UserStore


def _read_password() -> str:
    if not sys.stdin.isatty():
        return sys.stdin.readline().rstrip("\r\n")
    first = getpass.getpass("Neues Passwort: ")
    if first != getpass.getpass("Wiederholen: "):
        raise SystemExit("Die Passwörter stimmen nicht überein.")
    return first


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.manage", description="Benutzer verwalten")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="Benutzer auflisten")
    reset = sub.add_parser("set-password", help="Passwort setzen (legt den Benutzer bei Bedarf an)")
    reset.add_argument("username")
    reset.add_argument("--admin", action="store_true", help="zusätzlich Rolle Administrator und aktiv setzen")
    args = parser.parse_args(argv)

    settings = Settings()
    db = Database(settings.sqlalchemy_url)
    try:
        db.initialize()
        store = UserStore(db, [UserSeed(settings.admin.username, settings.admin.password, "Administrator", Role.ADMIN)])
        store.bootstrap()  # same initial state as the backend start
        if args.command == "list":
            for u in store.all():
                state = "aktiv" if u.active else "gesperrt"
                print(f"{u.username:<24} {u.role.value:<11} {state:<9} {u.display_name}")
            return 0

        if not re.match(USERNAME_PATTERN, args.username):
            print("Ungültiger Benutzername", file=sys.stderr)
            return 2
        password = _read_password()
        if len(password) < MIN_PASSWORD_LENGTH:
            print(f"Das Passwort braucht mindestens {MIN_PASSWORD_LENGTH} Zeichen.", file=sys.stderr)
            return 2
        existing = {u.username.lower() for u in store.all()}
        if args.username.lower() in existing:
            patch = UserUpdate(
                password=password, role=Role.ADMIN if args.admin else None, active=True if args.admin else None
            )
            store.update(args.username, patch)
        else:
            role = Role.ADMIN if args.admin else Role.VIEWER
            store.create(UserCreate(username=args.username, display_name=args.username, role=role, password=password))
        try:
            client = redis.Redis.from_url(settings.redis_url.get_secret_value(), socket_timeout=3)
            RedisSessionStore(client, 60).destroy_user(args.username)
        except DatastoreUnavailableError:
            print("Hinweis: Redis nicht erreichbar, bestehende Sitzungen laufen ab.", file=sys.stderr)
        print(f"Passwort für {args.username} gesetzt.")
        return 0
    except (AppError, DatastoreUnavailableError) as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())

"""User accounts in PostgreSQL. Seed users from the configuration only bootstrap an empty table."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Row, func, insert, select, update
from sqlalchemy import delete as sql_delete
from sqlalchemy.engine import Connection
from sqlalchemy.exc import IntegrityError

from app.core.errors import AppError, not_found
from app.core.passwords import hash_password, verify_password
from app.models.auth import Role, User, UserAccount, UserCreate, UserUpdate
from app.services.db import Database, users

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class UserSeed:
    username: str
    password: str
    display_name: str
    role: Role


def last_admin() -> AppError:
    return AppError(409, "LAST_ADMIN", "At least one active administrator is required")


def _account(row: Row[Any]) -> UserAccount:
    return UserAccount(
        username=row.username,
        display_name=row.display_name,
        role=Role(row.role),
        active=row.active,
        created_at=row.created_at,
        updated_at=row.updated_at,
        last_login_at=row.last_login_at,
    )


class UserStore:
    def __init__(self, db: Database, seeds: list[UserSeed]) -> None:
        self._db = db
        self._seeds = seeds
        self._dummy_hash: str | None = None

    # -- Bootstrap ----------------------------------------------------------------
    def bootstrap(self) -> int:
        """Inserts the seed users when the table is empty. Returns the number created."""
        with self._db.begin() as conn:
            if conn.execute(select(func.count()).select_from(users)).scalar_one() > 0:
                return 0
            for seed in self._seeds:
                conn.execute(
                    insert(users).values(
                        username=seed.username,
                        display_name=seed.display_name,
                        role=seed.role.value,
                        password_hash=hash_password(seed.password),
                    )
                )
        logger.info("User table bootstrapped with %d seed users", len(self._seeds))
        return len(self._seeds)

    # -- Authentication -----------------------------------------------------------
    def authenticate(self, username: str, password: str) -> User | None:
        with self._db.begin() as conn:
            row = self._row(conn, username)
        if self._dummy_hash is None:
            self._dummy_hash = hash_password("dummy-password-for-timing")
        # Always verify (constant time for unknown and inactive users)
        ok = verify_password(password, row.password_hash if row is not None else self._dummy_hash)
        if row is None or not ok or not row.active:
            return None
        with self._db.begin() as conn:
            conn.execute(update(users).where(users.c.id == row.id).values(last_login_at=datetime.now(UTC)))
        return User(username=row.username, display_name=row.display_name, role=Role(row.role))

    def verify(self, username: str, password: str) -> bool:
        with self._db.begin() as conn:
            row = self._row(conn, username)
        return row is not None and verify_password(password, row.password_hash)

    # -- Management ---------------------------------------------------------------
    def all(self) -> list[UserAccount]:
        with self._db.begin() as conn:
            rows = conn.execute(select(users).order_by(func.lower(users.c.username))).all()
        return [_account(r) for r in rows]

    def get(self, username: str) -> UserAccount:
        with self._db.begin() as conn:
            row = self._row(conn, username)
        if row is None:
            raise not_found("User")
        return _account(row)

    def create(self, data: UserCreate) -> UserAccount:
        try:
            with self._db.begin() as conn:
                conn.execute(
                    insert(users).values(
                        username=data.username,
                        display_name=data.display_name,
                        role=data.role.value,
                        password_hash=hash_password(data.password),
                        active=data.active,
                    )
                )
        except IntegrityError as exc:
            raise AppError(409, "USER_EXISTS", "A user with this name already exists") from exc
        return self.get(data.username)

    def update(self, username: str, patch: UserUpdate) -> tuple[UserAccount, bool]:
        """Applies the patch. Returns the account and whether existing sessions must be revoked."""
        values: dict[str, Any] = {}
        if patch.display_name is not None:
            values["display_name"] = patch.display_name
        if patch.role is not None:
            values["role"] = patch.role.value
        if patch.active is not None:
            values["active"] = patch.active
        if patch.password is not None:
            values["password_hash"] = hash_password(patch.password)
        with self._db.begin() as conn:
            self._lock_admins(conn)
            row = self._row(conn, username)
            if row is None:
                raise not_found("User")
            if values:
                values["updated_at"] = datetime.now(UTC)
                conn.execute(update(users).where(users.c.id == row.id).values(**values))
                self._ensure_admin(conn)
            new = self._row(conn, username)
        assert new is not None
        revoke = new.role != row.role or new.active != row.active or new.password_hash != row.password_hash
        return _account(new), revoke

    def set_password(self, username: str, password: str) -> None:
        self.update(username, UserUpdate(password=password))

    def delete(self, username: str) -> None:
        with self._db.begin() as conn:
            self._lock_admins(conn)
            row = self._row(conn, username)
            if row is None:
                raise not_found("User")
            conn.execute(sql_delete(users).where(users.c.id == row.id))
            self._ensure_admin(conn)

    # -- Helpers ------------------------------------------------------------------
    @staticmethod
    def _row(conn: Connection, username: str) -> Row[Any] | None:
        return conn.execute(select(users).where(func.lower(users.c.username) == username.lower())).first()

    @staticmethod
    def _lock_admins(conn: Connection) -> None:
        # Serializes concurrent changes to administrators (last-admin check below)
        conn.execute(select(users.c.id).where(users.c.role == Role.ADMIN.value).with_for_update()).all()

    @staticmethod
    def _ensure_admin(conn: Connection) -> None:
        # Checked inside the transaction: a violation rolls the change back
        admins = conn.execute(
            select(func.count()).select_from(users).where(users.c.role == Role.ADMIN.value, users.c.active.is_(True))
        ).scalar_one()
        if admins == 0:
            raise last_admin()

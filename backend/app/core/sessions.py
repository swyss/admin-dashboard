"""Session store in Redis (Docker container) with sliding expiration."""

from __future__ import annotations

import secrets
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Protocol

import redis

from app.core.errors import DatastoreUnavailableError
from app.models.auth import User


@dataclass
class Session:
    id: str
    user: User
    expires_at: float


class SessionStore(Protocol):
    def create(self, user: User) -> Session: ...
    def get(self, session_id: str) -> Session | None: ...
    def destroy(self, session_id: str) -> None: ...
    def destroy_user(self, username: str) -> int: ...
    def ping(self) -> bool: ...
    def close(self) -> None: ...


class RedisSessionStore:
    """Sessions in Redis: survive backend restarts and work across processes.

    Keys expire via TTL (sliding expiration with GETEX). The user object is
    stored as JSON; session ids are random 256-bit tokens.
    """

    PREFIX = "session:"
    USER_PREFIX = "user-sessions:"

    def __init__(self, client: redis.Redis, ttl_seconds: int) -> None:
        self._redis = client
        self._ttl = ttl_seconds

    def create(self, user: User) -> Session:
        session = Session(secrets.token_urlsafe(32), user, time.time() + self._ttl)
        index = self.USER_PREFIX + user.username.lower()
        with _unavailable_on_error():
            pipe = self._redis.pipeline()
            pipe.set(self.PREFIX + session.id, user.model_dump_json(), ex=self._ttl)
            pipe.sadd(index, session.id)
            pipe.expire(index, self._ttl)
            pipe.execute()
        return session

    def get(self, session_id: str) -> Session | None:
        with _unavailable_on_error():
            raw = self._redis.getex(self.PREFIX + session_id, ex=self._ttl)
        if raw is None:
            return None
        user = User.model_validate_json(raw)
        with _unavailable_on_error():
            self._redis.expire(self.USER_PREFIX + user.username.lower(), self._ttl)
        return Session(session_id, user, time.time() + self._ttl)

    def destroy(self, session_id: str) -> None:
        with _unavailable_on_error():
            self._redis.delete(self.PREFIX + session_id)

    def destroy_user(self, username: str) -> int:
        """Revokes all sessions of a user (role, password or status changed)."""
        index = self.USER_PREFIX + username.lower()
        with _unavailable_on_error():
            ids = [i.decode() if isinstance(i, bytes) else str(i) for i in self._redis.smembers(index)]
            pipe = self._redis.pipeline()
            for sid in ids:
                pipe.delete(self.PREFIX + sid)
            pipe.delete(index)
            pipe.execute()
        return len(ids)

    def ping(self) -> bool:
        try:
            return bool(self._redis.ping())
        except redis.RedisError:
            return False

    def close(self) -> None:
        self._redis.close()


@contextmanager
def _unavailable_on_error() -> Iterator[None]:
    try:
        yield
    except redis.RedisError as exc:
        raise DatastoreUnavailableError(f"Redis unavailable: {type(exc).__name__}") from exc

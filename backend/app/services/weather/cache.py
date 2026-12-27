"""JSON response cache in Redis with a stale fallback copy (served when a provider fails)."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any, Protocol

import redis.asyncio as aioredis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)
STALE_TTL_SECONDS = 24 * 3600


@dataclass
class CacheEntry:
    payload: Any
    fetched_at: float


class ResponseCache(Protocol):
    async def get(self, key: str) -> CacheEntry | None: ...
    async def get_stale(self, key: str) -> CacheEntry | None: ...
    async def put(self, key: str, payload: Any, fetched_at: float, ttl: int) -> None: ...
    async def close(self) -> None: ...


class RedisResponseCache:
    """Fresh entry `weather:<key>` (provider TTL) plus `weather-stale:<key>` (24 h).

    Cache failures never break the weather API: they are logged and treated as a miss.
    """

    def __init__(self, client: aioredis.Redis) -> None:
        self._redis = client

    @classmethod
    def from_url(cls, url: str) -> RedisResponseCache:
        return cls(aioredis.Redis.from_url(url, socket_timeout=3, socket_connect_timeout=3))

    async def get(self, key: str) -> CacheEntry | None:
        return await self._read("weather:" + key)

    async def get_stale(self, key: str) -> CacheEntry | None:
        return await self._read("weather-stale:" + key)

    async def put(self, key: str, payload: Any, fetched_at: float, ttl: int) -> None:
        raw = json.dumps({"payload": payload, "fetchedAt": fetched_at}, separators=(",", ":"))
        try:
            pipe = self._redis.pipeline()
            pipe.set("weather:" + key, raw, ex=max(1, ttl))
            pipe.set("weather-stale:" + key, raw, ex=STALE_TTL_SECONDS)
            await pipe.execute()
        except RedisError as exc:
            logger.warning("Weather cache write failed: %s", type(exc).__name__)

    async def _read(self, key: str) -> CacheEntry | None:
        try:
            raw = await self._redis.get(key)
        except RedisError as exc:
            logger.warning("Weather cache read failed: %s", type(exc).__name__)
            return None
        if raw is None:
            return None
        try:
            data = json.loads(raw)
            return CacheEntry(data["payload"], float(data["fetchedAt"]))
        except (ValueError, KeyError, TypeError):
            return None

    async def close(self) -> None:
        await self._redis.aclose()


class MemoryResponseCache:
    """In-process cache (tests and fallback)."""

    def __init__(self) -> None:
        self.fresh: dict[str, CacheEntry] = {}
        self.stale: dict[str, CacheEntry] = {}

    async def get(self, key: str) -> CacheEntry | None:
        return self.fresh.get(key)

    async def get_stale(self, key: str) -> CacheEntry | None:
        return self.stale.get(key)

    async def put(self, key: str, payload: Any, fetched_at: float, ttl: int) -> None:
        self.fresh[key] = self.stale[key] = CacheEntry(payload, fetched_at)

    async def close(self) -> None:
        return None

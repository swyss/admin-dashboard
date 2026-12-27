"""All git-backed repositories of the installation and their background sync."""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Iterator

from starlette.concurrency import run_in_threadpool

from app.core.errors import AppError

from .git import GitConflictError, GitError, GitRepository, RepoConfig

logger = logging.getLogger(__name__)


class RepoRegistry:
    def __init__(self, configs: list[RepoConfig], sync_interval: int) -> None:
        self._repos = {c.key: GitRepository(c) for c in configs}
        self._interval = sync_interval
        self._last_periodic = 0.0

    def __iter__(self) -> Iterator[GitRepository]:
        return iter(self._repos.values())

    def get(self, key: str) -> GitRepository:
        repo = self._repos.get(key)
        if repo is None:
            raise AppError(404, "NOT_FOUND", "Repository not found")
        if not repo.available:
            raise AppError(
                503,
                "REPOSITORY_UNAVAILABLE",
                f"Repository {key} is not available: {repo.state.last_error or 'not initialized'}",
            )
        return repo

    def keys(self) -> list[str]:
        return list(self._repos)

    def reconfigure(self, configs: list[RepoConfig], sync_interval: int) -> list[str]:
        """Replaces repositories whose configuration changed. Returns their keys (to initialize)."""
        self._interval = sync_interval
        changed = []
        for config in configs:
            current = self._repos.get(config.key)
            if current is None or current.config != config:
                self._repos[config.key] = GitRepository(config)
                changed.append(config.key)
        return changed

    def initialize(self, keys: list[str] | None = None) -> None:
        """Clones or initializes the repositories (all by default); failures disable only that app."""
        for repo in self._repos.values():
            if keys is not None and repo.config.key not in keys:
                continue
            try:
                repo.ensure()
            except (GitError, OSError) as exc:
                repo.state.last_error = str(exc)
                logger.error("Repository %s unavailable: %s", repo.config.key, exc)

    async def sync(self, key: str) -> None:
        await run_in_threadpool(self.get(key).sync)

    async def run_pending(self) -> None:
        """Called by the monitor loop: pushes fresh commits, pulls periodically."""
        periodic = self._interval > 0 and time.monotonic() - self._last_periodic >= self._interval
        if periodic:
            self._last_periodic = time.monotonic()
        for repo in self._repos.values():
            if not repo.available or not repo.config.url or repo.state.conflict:
                continue
            if not (periodic or repo.state.pending):
                continue
            try:
                await run_in_threadpool(repo.sync)
            except GitConflictError:
                logger.warning("Repository %s: sync conflict, local commits kept", repo.config.key)
            except GitError as exc:
                logger.warning("Repository %s: sync failed: %s", repo.config.key, exc)
            await asyncio.sleep(0)

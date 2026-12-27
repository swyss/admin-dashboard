"""Status, synchronisation and conflict resolution of the git-backed apps."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path
from starlette.concurrency import run_in_threadpool

from app.context import Ctx
from app.core.errors import AppError
from app.core.security import AdminUser, ControllerUser, CurrentUser
from app.models.repos import ConflictResolution, RepoStatus
from app.services.gitrepo.git import GitConflictError, GitError, RepoStatusInfo

router = APIRouter(prefix="/repos", tags=["repos"])
RepoKey = Annotated[str, Path(pattern=r"^[a-z]{1,20}$")]


def to_model(info: RepoStatusInfo) -> RepoStatus:
    return RepoStatus(**info.__dict__)


@router.get("", response_model=list[RepoStatus])
async def list_repos(_user: CurrentUser, ctx: Ctx) -> list[RepoStatus]:
    return [to_model(await run_in_threadpool(repo.status)) for repo in ctx.repos]


@router.post("/{key}/sync", response_model=RepoStatus)
async def sync(key: RepoKey, _user: ControllerUser, ctx: Ctx) -> RepoStatus:
    repo = ctx.repos.get(key)
    if not repo.config.url:
        raise AppError(409, "NO_REMOTE", "No remote configured for this repository")
    try:
        await run_in_threadpool(repo.sync)
    except GitConflictError as exc:
        raise AppError(409, "SYNC_CONFLICT", str(exc)) from exc
    except GitError as exc:
        raise AppError(502, "SYNC_FAILED", str(exc)) from exc
    return to_model(await run_in_threadpool(repo.status))


@router.post("/{key}/adopt-remote", response_model=ConflictResolution)
async def adopt_remote(key: RepoKey, _admin: AdminUser, ctx: Ctx) -> ConflictResolution:
    """Resolves a conflict: local commits move to a backup branch, the remote state wins."""
    repo = ctx.repos.get(key)
    try:
        backup = await run_in_threadpool(repo.adopt_remote)
    except GitError as exc:
        raise AppError(502, "SYNC_FAILED", str(exc)) from exc
    return ConflictResolution(backup_branch=backup)

"""User management (administrators only)."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Path, Response
from starlette.concurrency import run_in_threadpool

from app.context import Ctx
from app.core.errors import AppError
from app.core.security import AdminUser, CurrentUser
from app.models.auth import USERNAME_PATTERN, Permission, Role, UserAccount, UserCreate, UserUpdate

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/users", tags=["users"])
Username = Annotated[str, Path(min_length=1, max_length=64, pattern=USERNAME_PATTERN)]

ALL, OPERATE, ADMIN = list(Role), [Role.ADMIN, Role.CONTROLLER], [Role.ADMIN]
PERMISSIONS: list[Permission] = [
    Permission(key="dashboards.view", roles=ALL),
    Permission(key="devices.view", roles=ALL),
    Permission(key="devices.control", roles=OPERATE),
    Permission(key="devices.configure", roles=ADMIN),
    Permission(key="devices.pair", roles=ADMIN),
    Permission(key="relationship.edit", roles=OPERATE),
    Permission(key="home.edit", roles=ADMIN),
    Permission(key="alarms.acknowledge", roles=ADMIN),
    Permission(key="users.manage", roles=ADMIN),
]


@router.get("/permissions", response_model=list[Permission])
async def permissions(_user: CurrentUser) -> list[Permission]:
    """Static role/permission matrix (enforced by the API dependencies)."""
    return PERMISSIONS


@router.get("", response_model=list[UserAccount])
async def list_users(_admin: AdminUser, ctx: Ctx) -> list[UserAccount]:
    return await run_in_threadpool(ctx.users.all)


@router.post("", response_model=UserAccount, status_code=201)
async def create_user(body: UserCreate, admin: AdminUser, ctx: Ctx) -> UserAccount:
    account = await run_in_threadpool(ctx.users.create, body)
    logger.info("User %s created by %s (role %s)", account.username, admin.username, account.role)
    return account


@router.patch("/{username}", response_model=UserAccount)
async def update_user(username: Username, body: UserUpdate, admin: AdminUser, ctx: Ctx) -> UserAccount:
    account, revoke = await run_in_threadpool(ctx.users.update, username, body)
    if revoke:
        # Role, status or password changed: existing sessions carry stale rights
        await run_in_threadpool(ctx.sessions.destroy_user, account.username)
    logger.info("User %s updated by %s (sessions revoked: %s)", account.username, admin.username, revoke)
    return account


@router.delete("/{username}", status_code=204)
async def delete_user(username: Username, admin: AdminUser, ctx: Ctx) -> Response:
    if username.lower() == admin.username.lower():
        raise AppError(409, "SELF_DELETE", "You cannot delete your own account")
    await run_in_threadpool(ctx.users.delete, username)
    await run_in_threadpool(ctx.sessions.destroy_user, username)
    logger.info("User %s deleted by %s", username, admin.username)
    return Response(status_code=204)

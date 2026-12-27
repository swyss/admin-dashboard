from __future__ import annotations

import logging

from fastapi import APIRouter, Request, Response
from starlette.concurrency import run_in_threadpool

from app.context import Ctx
from app.core.errors import AppError, invalid_credentials
from app.core.security import CurrentUser, client_ip
from app.models.auth import LoginRequest, PasswordChange, User

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=User)
async def login(body: LoginRequest, request: Request, response: Response, ctx: Ctx) -> User:
    if not ctx.login_limiter.hit(client_ip(request)):
        raise AppError(429, "RATE_LIMITED", "Too many login attempts")

    # scrypt is CPU bound: keep the event loop responsive
    user = await run_in_threadpool(ctx.users.authenticate, body.username, body.password)
    if user is None:
        logger.warning("Failed login attempt for %r from %s", body.username, client_ip(request))
        raise invalid_credentials()

    # Rotate session on login (session fixation)
    if request.state.session_id:
        await run_in_threadpool(ctx.sessions.destroy, request.state.session_id)
    await _new_session(user, response, ctx)
    logger.info("User %s logged in", user.username)
    return user


async def _new_session(user: User, response: Response, ctx: Ctx) -> None:
    session = await run_in_threadpool(ctx.sessions.create, user)
    response.set_cookie(
        ctx.settings.cookie_name,
        session.id,
        max_age=ctx.settings.session_ttl_minutes * 60,
        httponly=True,
        secure=ctx.settings.secure_cookies,
        samesite="strict",
        path="/",
    )


@router.post("/logout", status_code=204)
async def logout(_user: CurrentUser, request: Request, response: Response, ctx: Ctx) -> Response:
    if request.state.session_id:
        await run_in_threadpool(ctx.sessions.destroy, request.state.session_id)
    response.delete_cookie(ctx.settings.cookie_name, path="/", secure=ctx.settings.secure_cookies, httponly=True)
    response.status_code = 204
    return response


@router.get("/me", response_model=User)
async def me(user: CurrentUser) -> User:
    return user


@router.post("/password", status_code=204)
async def change_password(
    body: PasswordChange, user: CurrentUser, request: Request, response: Response, ctx: Ctx
) -> Response:
    """Changes the own password. Revokes all sessions of the user and issues a new one."""
    if not ctx.login_limiter.hit(client_ip(request)):
        raise AppError(429, "RATE_LIMITED", "Too many attempts")
    if not await run_in_threadpool(ctx.users.verify, user.username, body.current_password):
        raise invalid_credentials()
    if body.new_password == body.current_password:
        raise AppError(400, "VALIDATION_ERROR", "The new password must differ from the current one")
    await run_in_threadpool(ctx.users.set_password, user.username, body.new_password)
    await run_in_threadpool(ctx.sessions.destroy_user, user.username)
    await _new_session(user, response, ctx)
    logger.info("User %s changed the password", user.username)
    response.status_code = 204
    return response

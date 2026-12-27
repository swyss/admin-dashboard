"""Security middleware (headers, CSRF, rate limit, session resolution) and auth dependencies."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends, Request
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp

from app.core.errors import DatastoreUnavailableError, forbidden, unauthorized
from app.core.rate_limit import RateLimiter
from app.core.sessions import SessionStore
from app.models.auth import Role, User

logger = logging.getLogger(__name__)
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})

API_CSP = "default-src 'none'; frame-ancestors 'none'"
# Vuetify injects theme styles at runtime, therefore 'unsafe-inline' for styles only.
APP_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
    "font-src 'self' data:; connect-src 'self'; media-src 'self' https:; object-src 'none'; "
    "base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


class SecurityMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app: ASGIApp,
        *,
        sessions: SessionStore,
        cookie_name: str,
        limiter: RateLimiter,
        hsts: bool,
    ) -> None:
        super().__init__(app)
        self._sessions = sessions
        self._cookie_name = cookie_name
        self._limiter = limiter
        self._hsts = hsts

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        is_api = request.url.path.startswith("/api/")
        response: Response

        if is_api and not self._limiter.hit(client_ip(request)):
            response = _error(429, "RATE_LIMITED", "Too many requests")
        elif (
            is_api
            and request.method not in SAFE_METHODS
            and request.headers.get("x-requested-with") != "XMLHttpRequest"
        ):
            # CSRF defence: custom header cannot be set cross-origin without a CORS preflight
            response = _error(403, "CSRF_REJECTED", "Missing X-Requested-With header")
        else:
            request.state.user = None
            request.state.session_id = None
            sid = request.cookies.get(self._cookie_name)
            try:
                session = await run_in_threadpool(self._sessions.get, sid) if sid else None
            except DatastoreUnavailableError:
                logger.warning("Session lookup failed: Redis unavailable")
                session = None
                if is_api:
                    response = _error(503, "DATASTORE_UNAVAILABLE", "Session store is currently unavailable")
                    return self._secure_headers(request, response, is_api)
            if session is not None:
                request.state.user = session.user
                request.state.session_id = session.id
            response = await call_next(request)
        return self._secure_headers(request, response, is_api)

    def _secure_headers(self, request: Request, response: Response, is_api: bool) -> Response:

        headers = response.headers
        headers.setdefault("X-Content-Type-Options", "nosniff")
        headers.setdefault("Referrer-Policy", "no-referrer")
        headers.setdefault("X-Frame-Options", "DENY")
        headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        headers.setdefault("Content-Security-Policy", API_CSP if is_api or request.url.path == "/health" else APP_CSP)
        if is_api:
            headers.setdefault("Cache-Control", "no-store")
        if self._hsts:
            headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


# -----------------------------------------------------------------------------
# Dependencies
# -----------------------------------------------------------------------------
def current_user(request: Request) -> User:
    user: User | None = getattr(request.state, "user", None)
    if user is None:
        raise unauthorized()
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def require_role(*roles: Role) -> Callable[[User], User]:
    def dependency(user: CurrentUser) -> User:
        if user.role not in roles:
            raise forbidden()
        return user

    return dependency


AdminUser = Annotated[User, Depends(require_role(Role.ADMIN))]
# Operate devices and edit shared data
ControllerUser = Annotated[User, Depends(require_role(Role.ADMIN, Role.CONTROLLER))]

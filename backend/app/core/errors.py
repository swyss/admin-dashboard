"""Uniform error responses: {"error": {"code": ..., "message": ...}}. Never leaks internals."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class DatastoreUnavailableError(RuntimeError):
    """A required data store (PostgreSQL, Redis, InfluxDB) is not reachable."""


class AppError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def unauthorized() -> AppError:
    return AppError(401, "UNAUTHORIZED", "Authentication required")


def invalid_credentials() -> AppError:
    return AppError(401, "INVALID_CREDENTIALS", "Invalid username or password")


def forbidden() -> AppError:
    return AppError(403, "FORBIDDEN", "Insufficient permissions")


def not_found(what: str = "Resource") -> AppError:
    return AppError(404, "NOT_FOUND", f"{what} not found")


def upstream_error(message: str = "Upstream service unavailable") -> AppError:
    return AppError(502, "UPSTREAM_ERROR", message)


def datastore_unavailable(name: str) -> AppError:
    return AppError(503, "DATASTORE_UNAVAILABLE", f"{name} is currently unavailable")


def _body(code: str, message: str) -> dict[str, dict[str, str]]:
    return {"error": {"code": code, "message": message}}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(_body(exc.code, exc.message), status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def _validation(_request: Request, exc: RequestValidationError) -> JSONResponse:
        details = "; ".join(
            f"{'.'.join(str(p) for p in err['loc'][1:]) or 'body'}: {err['msg']}" for err in exc.errors()
        )
        return JSONResponse(_body("VALIDATION_ERROR", details[:1000]), status_code=400)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED", 413: "PAYLOAD_TOO_LARGE"}.get(
            exc.status_code, "HTTP_ERROR"
        )
        message = "Route not found" if exc.status_code == 404 else str(exc.detail)
        return JSONResponse(_body(code, message), status_code=exc.status_code)

    @app.exception_handler(DatastoreUnavailableError)
    @app.exception_handler(OperationalError)
    async def _datastore(request: Request, exc: Exception) -> JSONResponse:
        logger.warning("Data store unavailable on %s %s: %s", request.method, request.url.path, exc)
        return JSONResponse(_body("DATASTORE_UNAVAILABLE", "A data store is currently unavailable"), status_code=503)

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
        return JSONResponse(_body("INTERNAL_ERROR", "Internal server error"), status_code=500)

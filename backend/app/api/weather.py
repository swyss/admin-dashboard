"""Weather from free European providers (authenticated users only, cached upstream calls)."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Query

from app.context import Ctx
from app.core.errors import AppError, upstream_error
from app.core.security import CurrentUser
from app.models.weather import GeoLocation, SourceStatus, WeatherReport
from app.services.weather.service import ProviderError, WeatherService

router = APIRouter(prefix="/weather", tags=["weather"])

Latitude = Annotated[float | None, Query(ge=-90, le=90)]
Longitude = Annotated[float | None, Query(ge=-180, le=180)]


def _service(ctx: Ctx) -> WeatherService:
    if ctx.weather is None:
        raise AppError(404, "WEATHER_DISABLED", "Weather is disabled (WEATHER_ENABLED=false)")
    return ctx.weather


@router.get("", response_model=WeatherReport)
async def report(
    _user: CurrentUser,
    ctx: Ctx,
    lat: Latitude = None,
    lon: Longitude = None,
    name: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    country: Annotated[str | None, Query(pattern=r"^[A-Za-z]{2}$")] = None,
    region: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
) -> WeatherReport:
    """Default location from the configuration, or `lat`/`lon` (both required together)."""
    if (lat is None) != (lon is None):
        raise AppError(400, "VALIDATION_ERROR", "lat and lon must be given together")
    return await _service(ctx).report(lat, lon, name, country, region)


@router.get("/locations", response_model=list[GeoLocation])
async def locations(
    _user: CurrentUser,
    ctx: Ctx,
    q: Annotated[str, Query(min_length=2, max_length=80)],
    language: Annotated[Literal["de", "en", "fr", "it"] | None, Query()] = None,
) -> list[GeoLocation]:
    try:
        return await _service(ctx).search(q, language)
    except ProviderError as exc:
        raise upstream_error("Location search unavailable") from exc


@router.get("/sources", response_model=list[SourceStatus])
async def sources(_user: CurrentUser, ctx: Ctx) -> list[SourceStatus]:
    """Status of the providers for the default location."""
    return (await _service(ctx).report()).sources

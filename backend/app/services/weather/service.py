"""Aggregates the providers into one report: parallel requests, Redis cache, partial results.

Every provider is optional: failures are reported per source (`sources[]`)
and a stale cached copy is used when available.
"""

from __future__ import annotations

import asyncio
import email.utils
import json
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal
from xml.etree.ElementTree import ParseError as ElementTreeError  # raised by defusedxml for malformed XML

import httpx
from defusedxml.common import DefusedXmlException

from app import __version__
from app.models.home import ForecastEntry, Weather
from app.models.weather import (
    AirQuality,
    GeoLocation,
    ProviderForecast,
    SourceStatus,
    StationObservation,
    WeatherReport,
    WeatherUnits,
    WeatherWarning,
)

from . import providers as p
from .cache import ResponseCache

logger = logging.getLogger(__name__)

MAX_RESPONSE_BYTES = 4 * 1024 * 1024
TTL_FORECAST = 15 * 60
TTL_AIR = 30 * 60
TTL_STATION = 10 * 60
TTL_WARNINGS = 5 * 60
TTL_GEOCODING = 7 * 24 * 3600
TTL_MET_MIN, TTL_MET_MAX = 10 * 60, 2 * 3600
ALL_PROVIDERS = ("open-meteo", "open-meteo-air", "met-norway", "bright-sky", "meteoalarm")


class ProviderError(Exception):
    """Readable, non-sensitive failure reason (shown in the source status)."""


@dataclass(frozen=True)
class WeatherConfig:
    latitude: float
    longitude: float
    location_name: str
    country_code: str
    language: Literal["de", "en"]
    contact: str
    timeout_seconds: float
    providers: tuple[str, ...]
    warning_regions: tuple[str, ...]


@dataclass
class _Loaded:
    payload: Any
    status: SourceStatus


class WeatherService:
    def __init__(
        self,
        config: WeatherConfig,
        cache: ResponseCache,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.config = config
        self._cache = cache
        self._clock = clock
        agent = f"modular-admin/{__version__}"
        if config.contact:
            agent += f" {config.contact}"  # MET Norway terms: identify the application and a contact
        self._http = httpx.AsyncClient(
            transport=transport,
            timeout=httpx.Timeout(config.timeout_seconds),
            follow_redirects=False,
            headers={"User-Agent": agent, "Accept": "application/json, application/atom+xml;q=0.9"},
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
        )
        self._locks: dict[str, asyncio.Lock] = {}

    def enabled(self, provider: str) -> bool:
        return provider in self.config.providers

    # -------------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------------
    async def report(
        self,
        latitude: float | None = None,
        longitude: float | None = None,
        name: str | None = None,
        country_code: str | None = None,
        region: str | None = None,
    ) -> WeatherReport:
        cfg = self.config
        lat = round(cfg.latitude if latitude is None else latitude, 4)
        lon = round(cfg.longitude if longitude is None else longitude, 4)
        is_default = latitude is None and longitude is None
        country = (country_code or (cfg.country_code if is_default else "")).upper()
        label = name or (cfg.location_name if is_default else f"{lat:.3f}, {lon:.3f}")
        regions = list(cfg.warning_regions) if is_default and cfg.warning_regions else [r for r in (label, region) if r]
        now = datetime.fromtimestamp(self._clock(), UTC)

        forecast, air, met, station, dwd_alerts, alarms = await asyncio.gather(
            self._forecast(lat, lon),
            self._air(lat, lon),
            self._met_norway(lat, lon),
            self._bright_sky_current(lat, lon, country),
            self._bright_sky_alerts(lat, lon, country),
            self._meteoalarm(country),
        )

        sources: list[SourceStatus] = []
        tz_name, current, hourly, daily, elevation = "UTC", None, [], [], None
        comparison: list[ProviderForecast] = []
        if forecast is not None:
            sources.append(forecast.status)
            if forecast.payload is not None:
                data = p.parse_open_meteo(forecast.payload, now)
                tz_name, current, hourly, daily, elevation = (
                    data.timezone,
                    data.current,
                    data.hourly,
                    data.daily,
                    data.elevation,
                )
                comparison.append(p.comparison_from_open_meteo(hourly))

        air_quality: AirQuality | None = None
        if air is not None:
            sources.append(air.status)
            if air.payload is not None:
                air_quality = p.parse_air_quality(air.payload, now)

        if met is not None:
            sources.append(met.status)
            if met.payload is not None:
                forecast_met = p.parse_met_norway(met.payload, now)
                if forecast_met.points:
                    comparison.append(forecast_met)

        observation: StationObservation | None = None
        warnings: list[WeatherWarning] = []
        if station is not None and station.payload is not None:
            observation = p.parse_bright_sky_current(station.payload)
        if dwd_alerts is not None and dwd_alerts.payload is not None:
            warnings += p.parse_bright_sky_alerts(dwd_alerts.payload, cfg.language, now)
        bright = [x.status for x in (station, dwd_alerts) if x is not None]
        if bright:
            # One status entry per provider: station and alerts are both Bright Sky
            merged = bright[0].model_copy()
            merged.ok = all(s.ok for s in bright)
            merged.stale = any(s.stale for s in bright)
            merged.error = "; ".join(s.error for s in bright if s.error) or None
            sources.append(merged)
        if alarms is not None:
            sources.append(alarms.status)
            if alarms.payload is not None:
                try:
                    warnings += p.parse_meteoalarm(alarms.payload, regions, now)
                except (ElementTreeError, DefusedXmlException, ValueError) as exc:
                    logger.warning("MeteoAlarm feed could not be parsed: %s", type(exc).__name__)
                    alarms.status.ok = False
                    alarms.status.error = "invalid response"

        rank = {"extreme": 0, "severe": 1, "moderate": 2, "minor": 3, "unknown": 4}
        warnings.sort(key=lambda w: (rank[w.severity], w.onset or now))
        return WeatherReport(
            location=GeoLocation(
                name=label[:120],
                latitude=lat,
                longitude=lon,
                elevation=elevation,
                country_code=country or None,
                admin1=region,
                timezone=tz_name,
            ),
            timezone=tz_name,
            generated_at=now,
            units=WeatherUnits(),
            current=current,
            hourly=hourly,
            daily=daily,
            air_quality=air_quality,
            comparison=comparison,
            station=observation,
            warnings=warnings,
            sources=sources,
        )

    async def search(self, query: str, language: str | None = None, count: int = 8) -> list[GeoLocation]:
        lang = language or self.config.language
        key = f"geo:{lang}:{count}:{query.strip().casefold()}"
        loaded = await self._load(
            p.OPEN_METEO,
            key,
            p.OPEN_METEO_GEOCODING_URL,
            p.geocoding_params(query.strip(), lang, count),
            TTL_GEOCODING,
        )
        if loaded.payload is None:
            raise ProviderError(loaded.status.error or "geocoding unavailable")
        return p.parse_geocoding(loaded.payload)

    async def home_weather(self) -> Weather:
        """Report mapped to the Home dashboard model (used without Home Assistant)."""
        report = await self.report()
        if report.current is None:
            raise ProviderError("no current weather")
        cur = report.current
        return Weather(
            entity_id="weather.open_meteo",
            location=report.location.name,
            condition=cur.condition,
            temperature=cur.temperature,
            apparent_temperature=cur.apparent_temperature,
            humidity=cur.humidity,
            pressure=cur.pressure_msl,
            wind_speed=cur.wind_speed,
            wind_bearing=cur.wind_direction,
            uv_index=cur.uv_index,
            updated_at=cur.time,
            daily=[
                ForecastEntry(
                    datetime=datetime.combine(d.date, datetime.min.time(), tzinfo=cur.time.tzinfo),
                    condition=d.condition,
                    temperature=d.temperature_max,
                    templow=d.temperature_min,
                    precipitation=d.precipitation_sum,
                    precipitation_probability=d.precipitation_probability_max,
                )
                for d in report.daily
            ],
            hourly=[
                ForecastEntry(
                    datetime=h.time,
                    condition=h.condition,
                    temperature=h.temperature,
                    precipitation=h.precipitation,
                    precipitation_probability=h.precipitation_probability,
                    is_daytime=h.is_day,
                )
                for h in report.hourly[:24]
            ],
        )

    async def close(self) -> None:
        await self._http.aclose()
        await self._cache.close()

    # -------------------------------------------------------------------------
    # Providers
    # -------------------------------------------------------------------------
    async def _forecast(self, lat: float, lon: float) -> _Loaded | None:
        if not self.enabled("open-meteo"):
            return None
        return await self._load(
            p.OPEN_METEO,
            f"om:{lat:.2f}:{lon:.2f}",
            p.OPEN_METEO_FORECAST_URL,
            p.forecast_params(lat, lon),
            TTL_FORECAST,
        )

    async def _air(self, lat: float, lon: float) -> _Loaded | None:
        if not self.enabled("open-meteo-air"):
            return None
        return await self._load(
            p.OPEN_METEO_AIR, f"aq:{lat:.2f}:{lon:.2f}", p.OPEN_METEO_AIR_URL, p.air_quality_params(lat, lon), TTL_AIR
        )

    async def _met_norway(self, lat: float, lon: float) -> _Loaded | None:
        if not self.enabled("met-norway"):
            return None
        if not self.config.contact:
            return _Loaded(None, _status(p.MET_NORWAY, ok=False, error="WEATHER_CONTACT not configured"))
        return await self._load(
            p.MET_NORWAY, f"met:{lat:.4f}:{lon:.4f}", p.MET_NORWAY_URL, p.met_norway_params(lat, lon), None
        )

    async def _bright_sky_current(self, lat: float, lon: float, country: str) -> _Loaded | None:
        if not self.enabled("bright-sky") or country != "DE":
            return None
        params = {"lat": f"{lat:.4f}", "lon": f"{lon:.4f}", "tz": "UTC"}
        return await self._load(p.BRIGHT_SKY, f"bs:{lat:.2f}:{lon:.2f}", p.BRIGHT_SKY_CURRENT_URL, params, TTL_STATION)

    async def _bright_sky_alerts(self, lat: float, lon: float, country: str) -> _Loaded | None:
        if not self.enabled("bright-sky") or country != "DE":
            return None
        params = {"lat": f"{lat:.4f}", "lon": f"{lon:.4f}", "tz": "UTC"}
        return await self._load(p.BRIGHT_SKY, f"bsa:{lat:.3f}:{lon:.3f}", p.BRIGHT_SKY_ALERTS_URL, params, TTL_WARNINGS)

    async def _meteoalarm(self, country: str) -> _Loaded | None:
        slug = p.METEOALARM_COUNTRIES.get(country)
        if not self.enabled("meteoalarm") or slug is None:
            return None
        url = p.METEOALARM_FEED_URL.format(slug=slug)
        return await self._load(p.METEOALARM, f"ma:{slug}", url, {}, TTL_WARNINGS, kind="text")

    # -------------------------------------------------------------------------
    # Fetch with cache, request coalescing and stale fallback
    # -------------------------------------------------------------------------
    async def _load(
        self,
        info: p.ProviderInfo,
        key: str,
        url: str,
        params: dict[str, str],
        ttl: int | None,
        *,
        kind: Literal["json", "text"] = "json",
    ) -> _Loaded:
        cached = await self._cache.get(key)
        if cached is not None:
            return _Loaded(cached.payload, _status(info, fetched_at=cached.fetched_at))
        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            cached = await self._cache.get(key)  # filled by a concurrent request
            if cached is not None:
                return _Loaded(cached.payload, _status(info, fetched_at=cached.fetched_at))
            try:
                payload, response_ttl = await self._fetch(url, params, kind)
            except ProviderError as exc:
                logger.warning("Weather provider %s failed: %s", info.id, exc)
                stale = await self._cache.get_stale(key)
                if stale is not None:
                    return _Loaded(
                        stale.payload, _status(info, stale=True, error=str(exc), fetched_at=stale.fetched_at)
                    )
                return _Loaded(None, _status(info, ok=False, error=str(exc)))
            finally:
                self._locks.pop(key, None)
            fetched = self._clock()
            await self._cache.put(key, payload, fetched, ttl if ttl is not None else response_ttl)
            return _Loaded(payload, _status(info, fetched_at=fetched))

    async def _fetch(self, url: str, params: dict[str, str], kind: Literal["json", "text"]) -> tuple[Any, int]:
        try:
            response = await self._http.get(url, params=params)
        except httpx.TimeoutException as exc:
            raise ProviderError("timeout") from exc
        except httpx.HTTPError as exc:
            raise ProviderError("connection failed") from exc
        if response.status_code == 429:
            raise ProviderError("rate limited (HTTP 429)")
        if response.status_code != 200:
            raise ProviderError(f"HTTP {response.status_code}")
        if len(response.content) > MAX_RESPONSE_BYTES:
            raise ProviderError("response too large")
        ttl = _expires_ttl(response.headers.get("expires"), self._clock())
        if kind == "text":
            return response.text, ttl
        try:
            payload = response.json()
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ProviderError("invalid response") from exc
        if not isinstance(payload, dict):
            raise ProviderError("invalid response")
        if payload.get("error") is True:  # Open-Meteo reports errors as {"error": true, "reason": ...}
            raise ProviderError("request rejected")
        return payload, ttl


def _status(
    info: p.ProviderInfo,
    *,
    ok: bool = True,
    stale: bool = False,
    error: str | None = None,
    fetched_at: float | None = None,
) -> SourceStatus:
    return SourceStatus(
        id=info.id,
        name=info.name,
        ok=ok,
        stale=stale,
        error=error,
        attribution=info.attribution,
        url=info.url,
        fetched_at=datetime.fromtimestamp(fetched_at, UTC) if fetched_at is not None else None,
    )


def _expires_ttl(header: str | None, now: float) -> int:
    """TTL from the Expires header (MET Norway caching rules), bounded."""
    if not header:
        return TTL_MET_MIN
    try:
        expires = email.utils.parsedate_to_datetime(header).timestamp()
    except (TypeError, ValueError):
        return TTL_MET_MIN
    return int(min(TTL_MET_MAX, max(TTL_MET_MIN, expires - now)))

"""Weather providers, aggregation, caching and API (providers mocked with httpx.MockTransport)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from app.services.weather import codes
from app.services.weather import providers as p
from app.services.weather.cache import MemoryResponseCache
from app.services.weather.service import WeatherConfig, WeatherService
from fastapi.testclient import TestClient

from tests import weather_fixtures as fx
from tests.conftest import VIEWER, login, make_context, make_settings

NOW_DT = datetime.fromtimestamp(fx.NOW, UTC)


class FakeProviders:
    """Routes requests by host/path to fixtures; records requests; can fail per host."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.fail: set[str] = set()

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        host, path = request.url.host, request.url.path
        if host in self.fail:
            return httpx.Response(503)
        routes: dict[tuple[str, str], Callable[[], Any]] = {
            ("api.open-meteo.com", "/v1/forecast"): fx.open_meteo_forecast,
            ("air-quality-api.open-meteo.com", "/v1/air-quality"): fx.open_meteo_air,
            ("geocoding-api.open-meteo.com", "/v1/search"): fx.geocoding,
            ("api.met.no", "/weatherapi/locationforecast/2.0/compact"): fx.met_norway,
            ("api.brightsky.dev", "/current_weather"): fx.bright_sky_current,
            ("api.brightsky.dev", "/alerts"): fx.bright_sky_alerts,
        }
        if host == "feeds.meteoalarm.org":
            return httpx.Response(200, text=fx.METEOALARM_ATOM, headers={"content-type": "application/atom+xml"})
        handler = routes.get((host, path))
        if handler is None:
            return httpx.Response(404)
        headers = {"expires": "Sun, 20 Dec 2026 11:00:00 GMT"} if host == "api.met.no" else {}
        return httpx.Response(200, json=handler(), headers=headers)

    def hosts(self) -> list[str]:
        return [r.url.host for r in self.requests]


def config(**overrides: Any) -> WeatherConfig:
    values: dict[str, Any] = {
        "latitude": 47.3769,
        "longitude": 8.5417,
        "location_name": "Zürich",
        "country_code": "CH",
        "language": "de",
        "contact": "admin@example.org",
        "timeout_seconds": 5.0,
        "providers": ("open-meteo", "open-meteo-air", "met-norway", "bright-sky", "meteoalarm"),
        "warning_regions": (),
    }
    values.update(overrides)
    return WeatherConfig(**values)


def service(fake: FakeProviders, cache: MemoryResponseCache | None = None, **overrides: Any) -> WeatherService:
    return WeatherService(
        config(**overrides), cache or MemoryResponseCache(), transport=httpx.MockTransport(fake), clock=lambda: fx.NOW
    )


# -----------------------------------------------------------------------------
# Parsers
# -----------------------------------------------------------------------------
def test_wmo_codes_map_to_conditions() -> None:
    assert codes.from_wmo(0, True) == "sunny"
    assert codes.from_wmo(1, False) == "clear-night"
    assert codes.from_wmo(65) == "pouring"
    assert codes.from_wmo(96) == "hail"
    assert codes.from_wmo(1234) == "exceptional"
    assert codes.from_met_symbol("heavyrainshowersandthunder_night") == "lightning-rainy"
    assert codes.from_met_symbol("clearsky_night") == "clear-night"
    assert codes.from_met_symbol("lightsleet") == "snowy-rainy"
    assert codes.from_bright_sky("partly-cloudy-night") == "partlycloudy"
    assert codes.severity("Severe") == "severe"
    assert codes.severity(None) == "unknown"


def test_open_meteo_forecast_is_parsed_with_local_time() -> None:
    data = p.parse_open_meteo(fx.open_meteo_forecast(), NOW_DT)
    assert data.timezone == "Europe/Zurich"
    assert data.current is not None
    assert data.current.condition == "rainy" and data.current.temperature == 3.4
    assert data.current.time.utcoffset() is not None and data.current.time.hour == 11
    # Hourly starts at the current hour (11:00 local = 10:00 UTC) and is capped
    assert len(data.hourly) == p.HOURLY_POINTS
    assert data.hourly[0].time.astimezone(UTC).hour == 10
    assert len(data.daily) == 7 and data.daily[3].condition == "snowy"
    assert data.daily[0].sunrise is not None and data.daily[0].sunrise.hour == 8


def test_air_quality_and_pollen() -> None:
    air = p.parse_air_quality(fx.open_meteo_air(), NOW_DT)
    assert air.current is not None and air.current.european_aqi == 34
    assert air.pollen_current is not None and air.pollen_current.alder == 1.5 and air.pollen_current.birch is None
    assert air.hourly and air.hourly[0].time.astimezone(UTC).hour == 10
    days = {d.date.isoformat(): d for d in air.pollen_daily}
    assert list(days)[:2] == ["2026-12-20", "2026-12-21"]
    assert days["2026-12-20"].alder is None and days["2026-12-20"].grass == 0.0  # daily maximum per species
    assert days["2026-12-21"].alder == 23.0


def test_met_norway_converts_wind_to_kmh() -> None:
    forecast = p.parse_met_norway(fx.met_norway(), NOW_DT)
    assert forecast.source == "met-norway"
    assert forecast.points[0].time == datetime(2026, 12, 20, 10, tzinfo=UTC)  # past steps skipped
    assert forecast.points[0].wind_speed == 12.6
    assert len(forecast.points) == p.COMPARISON_POINTS


def test_bright_sky_station_and_alerts() -> None:
    station = p.parse_bright_sky_current(fx.bright_sky_current())
    assert station is not None and station.station_name == "Münster/Osnabrück" and station.condition == "rainy"
    alerts = p.parse_bright_sky_alerts(fx.bright_sky_alerts(), "de", NOW_DT)
    assert len(alerts) == 1  # expired alert removed
    assert alerts[0].headline == "Amtliche WARNUNG vor STURMBÖEN" and alerts[0].severity == "moderate"
    assert alerts[0].area == "Stadt Münster"


def test_meteoalarm_filters_area_and_expired() -> None:
    warnings = p.parse_meteoalarm(fx.METEOALARM_ATOM, ["Zürich"], NOW_DT)
    assert [w.event for w in warnings] == ["Wind warning level 3"]
    assert warnings[0].severity == "severe" and warnings[0].url and warnings[0].url.startswith("https://")
    assert len(p.parse_meteoalarm(fx.METEOALARM_ATOM, [], NOW_DT)) == 2


def test_meteoalarm_rejects_entity_expansion() -> None:
    bomb = '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><feed>&a;</feed>'
    with pytest.raises(Exception, match=r"(?i)entit"):
        p.parse_meteoalarm(bomb, [], NOW_DT)


def test_geocoding_without_results() -> None:
    assert p.parse_geocoding({"generationtime_ms": 0.2}) == []
    found = p.parse_geocoding(fx.geocoding())
    assert found[0].country_code == "CH" and found[0].admin1 == "Zürich"


# -----------------------------------------------------------------------------
# Aggregation
# -----------------------------------------------------------------------------
async def test_report_combines_all_providers() -> None:
    fake = FakeProviders()
    weather = service(fake)
    report = await weather.report()
    assert report.location.name == "Zürich" and report.timezone == "Europe/Zurich"
    assert report.current is not None and report.air_quality is not None
    assert {c.source for c in report.comparison} == {"open-meteo", "met-norway"}
    assert [w.event for w in report.warnings] == ["Wind warning level 3"]
    assert report.station is None  # Bright Sky only for Germany
    assert {s.id for s in report.sources} == {"open-meteo", "open-meteo-air", "met-norway", "meteoalarm"}
    assert all(s.ok for s in report.sources)
    met = next(r for r in fake.requests if r.url.host == "api.met.no")
    assert met.headers["user-agent"].endswith("admin@example.org")  # MET Norway terms
    assert met.url.params["lat"] == "47.3769"
    await weather.close()


async def test_germany_uses_bright_sky() -> None:
    fake = FakeProviders()
    weather = service(fake)
    report = await weather.report(52.0, 7.6, "Münster", "de", "Münster")
    assert report.station is not None and report.station.source == "bright-sky"
    assert any(w.source == "bright-sky" for w in report.warnings)
    assert "feeds.meteoalarm.org" in fake.hosts()
    assert sum(1 for s in report.sources if s.id == "bright-sky") == 1
    await weather.close()


async def test_responses_are_cached() -> None:
    fake = FakeProviders()
    weather = service(fake)
    await weather.report()
    first = len(fake.requests)
    await weather.report()
    assert len(fake.requests) == first
    await weather.close()


async def test_failed_provider_is_reported_and_stale_copy_used() -> None:
    fake = FakeProviders()
    cache = MemoryResponseCache()
    weather = service(fake, cache)
    await weather.report()
    cache.fresh.clear()  # fresh entries expired
    fake.fail = {"api.open-meteo.com", "api.met.no"}
    report = await weather.report()
    om = next(s for s in report.sources if s.id == "open-meteo")
    assert om.ok and om.stale and om.error == "HTTP 503"
    assert report.current is not None

    fresh_fake = FakeProviders()
    fresh_fake.fail = {"air-quality-api.open-meteo.com"}
    report = await service(fresh_fake).report()
    air = next(s for s in report.sources if s.id == "open-meteo-air")
    assert not air.ok and report.air_quality is None and report.current is not None
    await weather.close()


async def test_met_norway_requires_contact() -> None:
    fake = FakeProviders()
    report = await service(fake, contact="").report()
    met = next(s for s in report.sources if s.id == "met-norway")
    assert not met.ok and met.error == "WEATHER_CONTACT not configured"
    assert "api.met.no" not in fake.hosts()


async def test_disabled_providers_are_not_called() -> None:
    fake = FakeProviders()
    report = await service(fake, providers=("open-meteo",)).report()
    assert set(fake.hosts()) == {"api.open-meteo.com"}
    assert [s.id for s in report.sources] == ["open-meteo"]


async def test_invalid_json_is_an_error() -> None:
    def broken(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>maintenance</html>")

    weather = WeatherService(
        config(providers=("open-meteo",)), MemoryResponseCache(), transport=httpx.MockTransport(broken)
    )
    report = await weather.report()
    assert report.sources[0].error == "invalid response" and report.current is None


async def test_home_weather_mapping() -> None:
    home = await service(FakeProviders()).home_weather()
    assert home.location == "Zürich" and home.condition == "rainy"
    assert len(home.daily) == 7 and len(home.hourly) == 24


# -----------------------------------------------------------------------------
# API
# -----------------------------------------------------------------------------
@pytest.fixture(scope="module")
def weather_client() -> Any:
    from app.main import create_app

    settings = make_settings()
    ctx = make_context(settings, weather=service(FakeProviders()))
    with TestClient(create_app(settings, ctx, start_simulator=False)) as c:
        yield c


def test_api_requires_login(weather_client: TestClient) -> None:
    weather_client.cookies.clear()
    assert weather_client.get("/api/v1/weather").status_code == 401


def test_api_report_and_validation(weather_client: TestClient) -> None:
    login(weather_client, VIEWER)
    res = weather_client.get("/api/v1/weather")
    assert res.status_code == 200
    body = res.json()
    assert body["current"]["temperature"] == 3.4 and body["sources"][0]["attribution"]
    assert weather_client.get("/api/v1/weather", params={"lat": 91, "lon": 8}).status_code == 400
    assert weather_client.get("/api/v1/weather", params={"lat": 47}).status_code == 400
    assert weather_client.get("/api/v1/weather", params={"lat": 47, "lon": 8, "country": "XYZ"}).status_code == 400


def test_api_location_search(weather_client: TestClient) -> None:
    login(weather_client, VIEWER)
    res = weather_client.get("/api/v1/weather/locations", params={"q": "Zürich"})
    assert res.status_code == 200 and res.json()[0]["countryCode"] == "CH"
    assert weather_client.get("/api/v1/weather/locations", params={"q": "Z"}).status_code == 400


def test_home_weather_uses_providers(weather_client: TestClient) -> None:
    login(weather_client, VIEWER)
    res = weather_client.get("/api/v1/home/weather")
    assert res.status_code == 200 and res.json()["entityId"] == "weather.open_meteo"


def test_settings_reject_unknown_provider() -> None:
    with pytest.raises(ValueError, match="Unknown weather providers"):
        make_settings(weather_providers="open-meteo,accuweather")

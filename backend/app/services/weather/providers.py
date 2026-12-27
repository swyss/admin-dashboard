"""Provider definitions and pure response parsers (no I/O; fixtures in the tests).

Endpoints are fixed constants: user input only ends up in validated query
parameters (latitude/longitude/search text), never in the host or path (SSRF).
"""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta, timezone, tzinfo
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from defusedxml import ElementTree

from app.models.weather import (
    AirQuality,
    AirQualityNow,
    AirQualityPoint,
    ComparisonPoint,
    CurrentWeather,
    DailyPoint,
    GeoLocation,
    HourlyPoint,
    PollenDay,
    PollenLevels,
    ProviderForecast,
    ProviderId,
    StationObservation,
    WeatherWarning,
)

from . import codes

HOURLY_POINTS = 48
COMPARISON_POINTS = 48
MS_TO_KMH = 3.6


@dataclass(frozen=True)
class ProviderInfo:
    id: ProviderId
    name: str
    attribution: str
    url: str


OPEN_METEO = ProviderInfo(
    "open-meteo", "Open-Meteo", "Weather data by Open-Meteo.com (CC BY 4.0)", "https://open-meteo.com/"
)
OPEN_METEO_AIR = ProviderInfo(
    "open-meteo-air",
    "Open-Meteo Air Quality (CAMS)",
    "Air quality by Open-Meteo.com based on CAMS European air quality forecasts (CC BY 4.0)",
    "https://open-meteo.com/en/docs/air-quality-api",
)
MET_NORWAY = ProviderInfo(
    "met-norway",
    "MET Norway",
    "Data from MET Norway (The Norwegian Meteorological Institute), CC BY 4.0",
    "https://api.met.no/",
)
BRIGHT_SKY = ProviderInfo(
    "bright-sky", "Bright Sky (DWD)", "Deutscher Wetterdienst (DWD), via Bright Sky", "https://brightsky.dev/"
)
METEOALARM = ProviderInfo(
    "meteoalarm",
    "MeteoAlarm (EUMETNET)",
    "Warnings: MeteoAlarm / EUMETNET and the national weather services",
    "https://meteoalarm.org/",
)

OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
OPEN_METEO_GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
MET_NORWAY_URL = "https://api.met.no/weatherapi/locationforecast/2.0/compact"
BRIGHT_SKY_CURRENT_URL = "https://api.brightsky.dev/current_weather"
BRIGHT_SKY_ALERTS_URL = "https://api.brightsky.dev/alerts"
METEOALARM_FEED_URL = "https://feeds.meteoalarm.org/feeds/meteoalarm-legacy-atom-{slug}"

# ISO 3166 alpha-2 -> MeteoAlarm feed name (fixed allow-list, no user input in the URL)
METEOALARM_COUNTRIES: dict[str, str] = {
    "AD": "andorra",
    "AT": "austria",
    "BA": "bosnia-herzegovina",
    "BE": "belgium",
    "BG": "bulgaria",
    "CH": "switzerland",
    "CY": "cyprus",
    "CZ": "czechia",
    "DE": "germany",
    "DK": "denmark",
    "EE": "estonia",
    "ES": "spain",
    "FI": "finland",
    "FR": "france",
    "GB": "united-kingdom",
    "GR": "greece",
    "HR": "croatia",
    "HU": "hungary",
    "IE": "ireland",
    "IL": "israel",
    "IS": "iceland",
    "IT": "italy",
    "LI": "switzerland",
    "LT": "lithuania",
    "LU": "luxembourg",
    "LV": "latvia",
    "MD": "moldova",
    "ME": "montenegro",
    "MK": "republic-of-north-macedonia",
    "MT": "malta",
    "NL": "netherlands",
    "NO": "norway",
    "PL": "poland",
    "PT": "portugal",
    "RO": "romania",
    "RS": "serbia",
    "SE": "sweden",
    "SI": "slovenia",
    "SK": "slovakia",
    "UA": "ukraine",
}

FORECAST_CURRENT = (
    "temperature_2m,relative_humidity_2m,apparent_temperature,dew_point_2m,is_day,precipitation,rain,snowfall,"
    "weather_code,cloud_cover,pressure_msl,surface_pressure,visibility,wind_speed_10m,wind_direction_10m,"
    "wind_gusts_10m,uv_index"
)
FORECAST_HOURLY = (
    "temperature_2m,apparent_temperature,relative_humidity_2m,dew_point_2m,precipitation_probability,precipitation,"
    "weather_code,pressure_msl,cloud_cover,visibility,wind_speed_10m,wind_direction_10m,wind_gusts_10m,uv_index,is_day"
)
FORECAST_DAILY = (
    "weather_code,temperature_2m_max,temperature_2m_min,apparent_temperature_max,apparent_temperature_min,sunrise,"
    "sunset,daylight_duration,sunshine_duration,uv_index_max,precipitation_sum,precipitation_hours,"
    "precipitation_probability_max,wind_speed_10m_max,wind_gusts_10m_max,wind_direction_10m_dominant"
)
POLLEN = ("alder", "birch", "grass", "mugwort", "olive", "ragweed")
AIR_CURRENT = (
    "european_aqi,european_aqi_pm2_5,european_aqi_pm10,european_aqi_nitrogen_dioxide,european_aqi_ozone,"
    "european_aqi_sulphur_dioxide,pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone,dust,uv_index,"
    "uv_index_clear_sky," + ",".join(f"{p}_pollen" for p in POLLEN)
)
AIR_HOURLY = "european_aqi,pm2_5,pm10,nitrogen_dioxide,ozone,uv_index," + ",".join(f"{p}_pollen" for p in POLLEN)


# -----------------------------------------------------------------------------
# Request parameters
# -----------------------------------------------------------------------------
def forecast_params(lat: float, lon: float) -> dict[str, str]:
    return {
        "latitude": f"{lat:.4f}",
        "longitude": f"{lon:.4f}",
        "current": FORECAST_CURRENT,
        "hourly": FORECAST_HOURLY,
        "daily": FORECAST_DAILY,
        "timezone": "auto",
        "forecast_days": "7",
        "wind_speed_unit": "kmh",
    }


def air_quality_params(lat: float, lon: float) -> dict[str, str]:
    return {
        "latitude": f"{lat:.4f}",
        "longitude": f"{lon:.4f}",
        "current": AIR_CURRENT,
        "hourly": AIR_HOURLY,
        "timezone": "auto",
        "forecast_days": "4",
    }


def met_norway_params(lat: float, lon: float) -> dict[str, str]:
    # MET Norway requires at most 4 decimals (better cache hit rate, otherwise 403)
    return {"lat": f"{lat:.4f}", "lon": f"{lon:.4f}"}


def geocoding_params(query: str, language: str, count: int) -> dict[str, str]:
    return {"name": query, "count": str(count), "language": language, "format": "json"}


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
def _num(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if math.isfinite(value) else None


def _int(value: Any) -> int | None:
    number = _num(value)
    return int(number) if number is not None else None


def _zone(payload: dict[str, Any]) -> tzinfo:
    name = payload.get("timezone")
    if isinstance(name, str):
        try:
            return ZoneInfo(name)
        except (ZoneInfoNotFoundError, ValueError):
            pass
    offset = _num(payload.get("utc_offset_seconds")) or 0.0
    return timezone(timedelta(seconds=offset))


def _local(value: Any, zone: tzinfo) -> datetime | None:
    """Open-Meteo returns local times without offset (timezone=auto)."""
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed.replace(tzinfo=zone) if parsed.tzinfo is None else parsed


def _iso(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _series(block: dict[str, Any], name: str, length: int) -> list[Any]:
    values = block.get(name)
    if not isinstance(values, list):
        return [None] * length
    return values + [None] * (length - len(values))


def _bool(value: Any) -> bool | None:
    number = _num(value)
    return None if number is None else number >= 1


# -----------------------------------------------------------------------------
# Open-Meteo forecast
# -----------------------------------------------------------------------------
@dataclass
class ForecastData:
    timezone: str
    current: CurrentWeather | None
    hourly: list[HourlyPoint]
    daily: list[DailyPoint]
    elevation: float | None


def parse_open_meteo(payload: dict[str, Any], now: datetime) -> ForecastData:
    zone = _zone(payload)
    tz_name = payload.get("timezone") if isinstance(payload.get("timezone"), str) else "UTC"

    current: CurrentWeather | None = None
    cur = payload.get("current")
    if isinstance(cur, dict) and (time := _local(cur.get("time"), zone)) is not None:
        is_day = _bool(cur.get("is_day"))
        code = _int(cur.get("weather_code"))
        current = CurrentWeather(
            time=time,
            condition=codes.from_wmo(code, is_day),
            weather_code=code,
            is_day=is_day,
            temperature=_num(cur.get("temperature_2m")),
            apparent_temperature=_num(cur.get("apparent_temperature")),
            humidity=_num(cur.get("relative_humidity_2m")),
            dew_point=_num(cur.get("dew_point_2m")),
            pressure_msl=_num(cur.get("pressure_msl")),
            surface_pressure=_num(cur.get("surface_pressure")),
            cloud_cover=_num(cur.get("cloud_cover")),
            visibility=_num(cur.get("visibility")),
            precipitation=_num(cur.get("precipitation")),
            rain=_num(cur.get("rain")),
            snowfall=_num(cur.get("snowfall")),
            wind_speed=_num(cur.get("wind_speed_10m")),
            wind_gusts=_num(cur.get("wind_gusts_10m")),
            wind_direction=_num(cur.get("wind_direction_10m")),
            uv_index=_num(cur.get("uv_index")),
        )

    hourly: list[HourlyPoint] = []
    block = payload.get("hourly")
    if isinstance(block, dict) and isinstance(block.get("time"), list):
        n = len(block["time"])
        cols = {name: _series(block, name, n) for name in FORECAST_HOURLY.split(",")}
        start = now.replace(minute=0, second=0, microsecond=0)
        for i, raw_time in enumerate(block["time"]):
            time = _local(raw_time, zone)
            if time is None or time < start:
                continue
            is_day = _bool(cols["is_day"][i])
            code = _int(cols["weather_code"][i])
            hourly.append(
                HourlyPoint(
                    time=time,
                    condition=codes.from_wmo(code, is_day),
                    weather_code=code,
                    is_day=is_day,
                    temperature=_num(cols["temperature_2m"][i]),
                    apparent_temperature=_num(cols["apparent_temperature"][i]),
                    humidity=_num(cols["relative_humidity_2m"][i]),
                    dew_point=_num(cols["dew_point_2m"][i]),
                    precipitation=_num(cols["precipitation"][i]),
                    precipitation_probability=_num(cols["precipitation_probability"][i]),
                    pressure_msl=_num(cols["pressure_msl"][i]),
                    cloud_cover=_num(cols["cloud_cover"][i]),
                    visibility=_num(cols["visibility"][i]),
                    wind_speed=_num(cols["wind_speed_10m"][i]),
                    wind_gusts=_num(cols["wind_gusts_10m"][i]),
                    wind_direction=_num(cols["wind_direction_10m"][i]),
                    uv_index=_num(cols["uv_index"][i]),
                )
            )
            if len(hourly) >= HOURLY_POINTS:
                break

    daily: list[DailyPoint] = []
    block = payload.get("daily")
    if isinstance(block, dict) and isinstance(block.get("time"), list):
        n = len(block["time"])
        cols = {name: _series(block, name, n) for name in FORECAST_DAILY.split(",")}
        for i, raw_day in enumerate(block["time"]):
            try:
                day = date.fromisoformat(str(raw_day))
            except ValueError:
                continue
            code = _int(cols["weather_code"][i])
            daily.append(
                DailyPoint(
                    date=day,
                    condition=codes.from_wmo(code),
                    weather_code=code,
                    temperature_max=_num(cols["temperature_2m_max"][i]),
                    temperature_min=_num(cols["temperature_2m_min"][i]),
                    apparent_temperature_max=_num(cols["apparent_temperature_max"][i]),
                    apparent_temperature_min=_num(cols["apparent_temperature_min"][i]),
                    precipitation_sum=_num(cols["precipitation_sum"][i]),
                    precipitation_probability_max=_num(cols["precipitation_probability_max"][i]),
                    precipitation_hours=_num(cols["precipitation_hours"][i]),
                    wind_speed_max=_num(cols["wind_speed_10m_max"][i]),
                    wind_gusts_max=_num(cols["wind_gusts_10m_max"][i]),
                    wind_direction_dominant=_num(cols["wind_direction_10m_dominant"][i]),
                    uv_index_max=_num(cols["uv_index_max"][i]),
                    sunrise=_local(cols["sunrise"][i], zone),
                    sunset=_local(cols["sunset"][i], zone),
                    daylight_seconds=_num(cols["daylight_duration"][i]),
                    sunshine_seconds=_num(cols["sunshine_duration"][i]),
                )
            )
    return ForecastData(str(tz_name), current, hourly, daily, _num(payload.get("elevation")))


def comparison_from_open_meteo(hourly: list[HourlyPoint]) -> ProviderForecast:
    return ProviderForecast(
        source=OPEN_METEO.id,
        name=OPEN_METEO.name,
        points=[
            ComparisonPoint(
                time=p.time,
                temperature=p.temperature,
                precipitation=p.precipitation,
                wind_speed=p.wind_speed,
                cloud_cover=p.cloud_cover,
            )
            for p in hourly[:COMPARISON_POINTS]
        ],
    )


# -----------------------------------------------------------------------------
# Open-Meteo air quality and pollen (CAMS Europe)
# -----------------------------------------------------------------------------
def parse_air_quality(payload: dict[str, Any], now: datetime) -> AirQuality:
    zone = _zone(payload)
    current: AirQualityNow | None = None
    pollen_current: PollenLevels | None = None
    cur = payload.get("current")
    if isinstance(cur, dict) and (time := _local(cur.get("time"), zone)) is not None:
        current = AirQualityNow(
            time=time,
            european_aqi=_num(cur.get("european_aqi")),
            european_aqi_pm2_5=_num(cur.get("european_aqi_pm2_5")),
            european_aqi_pm10=_num(cur.get("european_aqi_pm10")),
            european_aqi_no2=_num(cur.get("european_aqi_nitrogen_dioxide")),
            european_aqi_o3=_num(cur.get("european_aqi_ozone")),
            european_aqi_so2=_num(cur.get("european_aqi_sulphur_dioxide")),
            pm2_5=_num(cur.get("pm2_5")),
            pm10=_num(cur.get("pm10")),
            no2=_num(cur.get("nitrogen_dioxide")),
            o3=_num(cur.get("ozone")),
            so2=_num(cur.get("sulphur_dioxide")),
            co=_num(cur.get("carbon_monoxide")),
            dust=_num(cur.get("dust")),
            uv_index=_num(cur.get("uv_index")),
            uv_index_clear_sky=_num(cur.get("uv_index_clear_sky")),
        )
        levels = {p: _num(cur.get(f"{p}_pollen")) for p in POLLEN}
        # Pollen is only modelled for Europe and during the season (otherwise null)
        if any(v is not None for v in levels.values()):
            pollen_current = PollenLevels(**levels)

    hourly: list[AirQualityPoint] = []
    pollen_max: dict[date, dict[str, float]] = defaultdict(dict)
    block = payload.get("hourly")
    if isinstance(block, dict) and isinstance(block.get("time"), list):
        n = len(block["time"])
        cols = {name: _series(block, name, n) for name in AIR_HOURLY.split(",")}
        start = now.replace(minute=0, second=0, microsecond=0)
        for i, raw_time in enumerate(block["time"]):
            time = _local(raw_time, zone)
            if time is None:
                continue
            for p in POLLEN:
                value = _num(cols[f"{p}_pollen"][i])
                if value is not None:
                    day = pollen_max[time.date()]
                    day[p] = max(day.get(p, 0.0), value)
            if time >= start and len(hourly) < HOURLY_POINTS:
                hourly.append(
                    AirQualityPoint(
                        time=time,
                        european_aqi=_num(cols["european_aqi"][i]),
                        pm2_5=_num(cols["pm2_5"][i]),
                        pm10=_num(cols["pm10"][i]),
                        no2=_num(cols["nitrogen_dioxide"][i]),
                        o3=_num(cols["ozone"][i]),
                        uv_index=_num(cols["uv_index"][i]),
                    )
                )
    today = now.astimezone(zone).date()
    pollen_daily = [PollenDay(date=d, **levels) for d, levels in sorted(pollen_max.items()) if d >= today]
    return AirQuality(current=current, hourly=hourly, pollen_current=pollen_current, pollen_daily=pollen_daily)


# -----------------------------------------------------------------------------
# Open-Meteo geocoding
# -----------------------------------------------------------------------------
def parse_geocoding(payload: dict[str, Any]) -> list[GeoLocation]:
    results = payload.get("results")  # absent when nothing was found
    if not isinstance(results, list):
        return []
    found: list[GeoLocation] = []
    for item in results:
        if not isinstance(item, dict):
            continue
        lat, lon = _num(item.get("latitude")), _num(item.get("longitude"))
        name = item.get("name")
        if lat is None or lon is None or not isinstance(name, str) or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            continue
        found.append(
            GeoLocation(
                id=_int(item.get("id")),
                name=name[:120],
                latitude=lat,
                longitude=lon,
                elevation=_num(item.get("elevation")),
                country=_str(item.get("country")),
                country_code=_str(item.get("country_code")),
                admin1=_str(item.get("admin1")),
                admin2=_str(item.get("admin2")),
                timezone=_str(item.get("timezone")),
                population=_int(item.get("population")),
            )
        )
    return found


def _str(value: Any, limit: int = 120) -> str | None:
    return value[:limit] if isinstance(value, str) and value else None


# -----------------------------------------------------------------------------
# MET Norway Locationforecast 2.0 (compact)
# -----------------------------------------------------------------------------
def parse_met_norway(payload: dict[str, Any], now: datetime) -> ProviderForecast:
    points: list[ComparisonPoint] = []
    props = payload.get("properties")
    series = props.get("timeseries") if isinstance(props, dict) else None
    start = now.replace(minute=0, second=0, microsecond=0)
    for entry in series if isinstance(series, list) else []:
        if not isinstance(entry, dict):
            continue
        time = _iso(entry.get("time"))
        data = entry.get("data")
        if time is None or time < start or not isinstance(data, dict):
            continue
        details = (data.get("instant") or {}).get("details") or {}
        next_hour = (data.get("next_1_hours") or {}).get("details") or {}
        wind = _num(details.get("wind_speed"))
        points.append(
            ComparisonPoint(
                time=time,
                temperature=_num(details.get("air_temperature")),
                precipitation=_num(next_hour.get("precipitation_amount")),
                wind_speed=round(wind * MS_TO_KMH, 1) if wind is not None else None,
                cloud_cover=_num(details.get("cloud_area_fraction")),
            )
        )
        if len(points) >= COMPARISON_POINTS:
            break
    return ProviderForecast(source=MET_NORWAY.id, name=MET_NORWAY.name, points=points)


def met_norway_condition(payload: dict[str, Any]) -> str | None:
    """Symbol of the first time step (for tests and diagnostics)."""
    try:
        first = payload["properties"]["timeseries"][0]["data"]
        return str(first["next_1_hours"]["summary"]["symbol_code"])
    except (KeyError, IndexError, TypeError):
        return None


# -----------------------------------------------------------------------------
# Bright Sky (DWD, Germany only)
# -----------------------------------------------------------------------------
def parse_bright_sky_current(payload: dict[str, Any]) -> StationObservation | None:
    weather = payload.get("weather")
    if not isinstance(weather, dict) or (time := _iso(weather.get("timestamp"))) is None:
        return None
    raw_sources = payload.get("sources")
    sources: list[Any] = raw_sources if isinstance(raw_sources, list) else []
    source = next((s for s in sources if isinstance(s, dict) and s.get("id") == weather.get("source_id")), None)
    if source is None and sources and isinstance(sources[0], dict):
        source = sources[0]
    source = source or {}
    return StationObservation(
        source=BRIGHT_SKY.id,
        station_name=str(source.get("station_name") or "DWD"),
        station_id=_str(source.get("dwd_station_id")) or _str(source.get("wmo_station_id")),
        distance_m=_num(source.get("distance")),
        latitude=_num(source.get("lat")),
        longitude=_num(source.get("lon")),
        height_m=_num(source.get("height")),
        time=time,
        condition=codes.from_bright_sky(weather.get("icon") if isinstance(weather.get("icon"), str) else None),
        temperature=_num(weather.get("temperature")),
        humidity=_num(weather.get("relative_humidity")),
        dew_point=_num(weather.get("dew_point")),
        pressure_msl=_num(weather.get("pressure_msl")),
        cloud_cover=_num(weather.get("cloud_cover")),
        visibility=_num(weather.get("visibility")),
        precipitation_60=_num(weather.get("precipitation_60")),
        sunshine_60=_num(weather.get("sunshine_60")),
        solar_60=_num(weather.get("solar_60")),
        wind_speed=_num(weather.get("wind_speed_10")),
        wind_gust=_num(weather.get("wind_gust_speed_10")),
        wind_direction=_num(weather.get("wind_direction_10")),
    )


def parse_bright_sky_alerts(payload: dict[str, Any], language: str, now: datetime) -> list[WeatherWarning]:
    alerts = payload.get("alerts")
    raw_location = payload.get("location")
    location: dict[str, Any] = raw_location if isinstance(raw_location, dict) else {}
    area = str(location.get("name") or "")
    lang = "de" if language == "de" else "en"
    result: list[WeatherWarning] = []
    for alert in alerts if isinstance(alerts, list) else []:
        if not isinstance(alert, dict):
            continue
        expires = _iso(alert.get("expires"))
        if expires is not None and expires < now:
            continue

        def text(name: str, alert: dict[str, Any] = alert) -> str:
            value = alert.get(f"{name}_{lang}") or alert.get(f"{name}_en") or ""
            return str(value)[:4000]

        result.append(
            WeatherWarning(
                id=f"dwd-{alert.get('alert_id') or alert.get('id')}",
                source=BRIGHT_SKY.id,
                event=text("event") or "Warning",
                headline=text("headline") or text("event"),
                description=text("description"),
                instruction=text("instruction"),
                severity=codes.severity(alert.get("severity")),
                urgency=_str(alert.get("urgency")),
                certainty=_str(alert.get("certainty")),
                area=area,
                onset=_iso(alert.get("onset")),
                expires=expires,
            )
        )
    return result


# -----------------------------------------------------------------------------
# MeteoAlarm Atom feed (CAP fields inside the Atom entries)
# -----------------------------------------------------------------------------
_ATOM = "{http://www.w3.org/2005/Atom}"
_CAP_NAMESPACES = ("urn:oasis:names:tc:emergency:cap:1.2", "urn:oasis:names:tc:emergency:cap:1.1")


def _cap(entry: Any, name: str) -> str:
    for ns in _CAP_NAMESPACES:
        node = entry.find(f"{{{ns}}}{name}")
        if node is not None and node.text:
            return str(node.text).strip()
    return ""


def parse_meteoalarm(xml_text: str, regions: list[str], now: datetime) -> list[WeatherWarning]:
    """Active warnings whose area matches one of the region names (case-insensitive).

    The legacy Atom feed contains one entry per warning and area. An empty
    region list returns all active warnings of the country.
    """
    root = ElementTree.fromstring(xml_text.encode())
    wanted = [r.casefold() for r in regions if r]
    result: list[WeatherWarning] = []
    for entry in root.iter(f"{_ATOM}entry"):
        area = _cap(entry, "areaDesc")
        if wanted and not any(w in area.casefold() or area.casefold() in w for w in wanted if area):
            continue
        if _cap(entry, "message_type").lower() == "cancel" or _cap(entry, "status").lower() in ("test", "exercise"):
            continue
        expires = _iso(_cap(entry, "expires"))
        if expires is not None and expires < now:
            continue
        title = entry.find(f"{_ATOM}title")
        link = entry.find(f"{_ATOM}link")
        identifier = _cap(entry, "identifier") or (entry.findtext(f"{_ATOM}id") or "").strip()
        event = _cap(entry, "event") or (title.text.strip() if title is not None and title.text else "Warning")
        href = link.get("href") if link is not None else None
        result.append(
            WeatherWarning(
                id=f"meteoalarm-{identifier}-{area}"[:200],
                source=METEOALARM.id,
                event=event[:200],
                headline=(title.text.strip() if title is not None and title.text else event)[:300],
                severity=codes.severity(_cap(entry, "severity")),
                urgency=_cap(entry, "urgency") or None,
                certainty=_cap(entry, "certainty") or None,
                area=area[:200],
                onset=_iso(_cap(entry, "onset")) or _iso(_cap(entry, "effective")),
                expires=expires,
                url=href if isinstance(href, str) and href.startswith("https://") else None,
            )
        )
    return result

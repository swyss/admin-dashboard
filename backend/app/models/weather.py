"""Weather report aggregated from several free European providers."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import Field

from .base import ApiModel
from .home import WeatherCondition

ProviderId = Literal["open-meteo", "open-meteo-air", "met-norway", "bright-sky", "meteoalarm"]
Severity = Literal["minor", "moderate", "severe", "extreme", "unknown"]


class SourceStatus(ApiModel):
    id: ProviderId
    name: str
    ok: bool
    stale: bool = False  # served from the fallback cache after an upstream error
    error: str | None = None
    attribution: str
    url: str
    fetched_at: dt.datetime | None = None


class GeoLocation(ApiModel):
    id: int | None = None
    name: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    elevation: float | None = None
    country: str | None = None
    country_code: str | None = None
    admin1: str | None = None
    admin2: str | None = None
    timezone: str | None = None
    population: int | None = None


class CurrentWeather(ApiModel):
    time: dt.datetime
    condition: WeatherCondition | None
    weather_code: int | None = None
    is_day: bool | None = None
    temperature: float | None = None
    apparent_temperature: float | None = None
    humidity: float | None = None
    dew_point: float | None = None
    pressure_msl: float | None = None
    surface_pressure: float | None = None
    cloud_cover: float | None = None
    visibility: float | None = None
    precipitation: float | None = None
    rain: float | None = None
    snowfall: float | None = None
    wind_speed: float | None = None
    wind_gusts: float | None = None
    wind_direction: float | None = None
    uv_index: float | None = None


class HourlyPoint(ApiModel):
    time: dt.datetime
    condition: WeatherCondition | None = None
    weather_code: int | None = None
    is_day: bool | None = None
    temperature: float | None = None
    apparent_temperature: float | None = None
    humidity: float | None = None
    dew_point: float | None = None
    precipitation: float | None = None
    precipitation_probability: float | None = None
    pressure_msl: float | None = None
    cloud_cover: float | None = None
    visibility: float | None = None
    wind_speed: float | None = None
    wind_gusts: float | None = None
    wind_direction: float | None = None
    uv_index: float | None = None


class DailyPoint(ApiModel):
    date: dt.date
    condition: WeatherCondition | None = None
    weather_code: int | None = None
    temperature_max: float | None = None
    temperature_min: float | None = None
    apparent_temperature_max: float | None = None
    apparent_temperature_min: float | None = None
    precipitation_sum: float | None = None
    precipitation_probability_max: float | None = None
    precipitation_hours: float | None = None
    wind_speed_max: float | None = None
    wind_gusts_max: float | None = None
    wind_direction_dominant: float | None = None
    uv_index_max: float | None = None
    sunrise: dt.datetime | None = None
    sunset: dt.datetime | None = None
    daylight_seconds: float | None = None
    sunshine_seconds: float | None = None


class AirQualityNow(ApiModel):
    time: dt.datetime
    european_aqi: float | None = None
    european_aqi_pm2_5: float | None = None
    european_aqi_pm10: float | None = None
    european_aqi_no2: float | None = None
    european_aqi_o3: float | None = None
    european_aqi_so2: float | None = None
    pm2_5: float | None = None
    pm10: float | None = None
    no2: float | None = None
    o3: float | None = None
    so2: float | None = None
    co: float | None = None
    dust: float | None = None
    uv_index: float | None = None
    uv_index_clear_sky: float | None = None


class AirQualityPoint(ApiModel):
    time: dt.datetime
    european_aqi: float | None = None
    pm2_5: float | None = None
    pm10: float | None = None
    no2: float | None = None
    o3: float | None = None
    uv_index: float | None = None


class PollenLevels(ApiModel):
    alder: float | None = None
    birch: float | None = None
    grass: float | None = None
    mugwort: float | None = None
    olive: float | None = None
    ragweed: float | None = None


class PollenDay(PollenLevels):
    date: dt.date


class AirQuality(ApiModel):
    current: AirQualityNow | None
    hourly: list[AirQualityPoint]
    pollen_current: PollenLevels | None
    pollen_daily: list[PollenDay]  # daily maximum (grains/m³)


class ComparisonPoint(ApiModel):
    time: dt.datetime
    temperature: float | None = None
    precipitation: float | None = None
    wind_speed: float | None = None
    cloud_cover: float | None = None


class ProviderForecast(ApiModel):
    source: ProviderId
    name: str
    points: list[ComparisonPoint]


class StationObservation(ApiModel):
    source: ProviderId
    station_name: str
    station_id: str | None = None
    distance_m: float | None = None
    latitude: float | None = None
    longitude: float | None = None
    height_m: float | None = None
    time: dt.datetime
    condition: WeatherCondition | None = None
    temperature: float | None = None
    humidity: float | None = None
    dew_point: float | None = None
    pressure_msl: float | None = None
    cloud_cover: float | None = None
    visibility: float | None = None
    precipitation_60: float | None = None
    sunshine_60: float | None = None  # minutes in the last hour
    solar_60: float | None = None  # kWh/m² in the last hour
    wind_speed: float | None = None
    wind_gust: float | None = None
    wind_direction: float | None = None


class WeatherWarning(ApiModel):
    id: str
    source: ProviderId
    event: str
    headline: str
    description: str = ""
    instruction: str = ""
    severity: Severity
    urgency: str | None = None
    certainty: str | None = None
    area: str = ""
    onset: dt.datetime | None = None
    expires: dt.datetime | None = None
    url: str | None = None


class WeatherUnits(ApiModel):
    temperature: str = "°C"
    wind_speed: str = "km/h"
    precipitation: str = "mm"
    pressure: str = "hPa"
    visibility: str = "m"
    concentration: str = "µg/m³"
    pollen: str = "grains/m³"


class WeatherReport(ApiModel):
    location: GeoLocation
    timezone: str
    generated_at: dt.datetime
    units: WeatherUnits
    current: CurrentWeather | None
    hourly: list[HourlyPoint]
    daily: list[DailyPoint]
    air_quality: AirQuality | None
    comparison: list[ProviderForecast]
    station: StationObservation | None
    warnings: list[WeatherWarning]
    sources: list[SourceStatus]

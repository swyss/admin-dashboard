"""Provider responses in the documented formats (live APIs are not called in tests)."""

from __future__ import annotations

from typing import Any

# Fixed clock: 2026-12-20 10:30 UTC = 11:30 Europe/Zurich
NOW = 1_797_762_600.0


def _hours(start_day: str, count: int) -> list[str]:
    day, hour = start_day, 0
    times = []
    for i in range(count):
        d = int(day[-2:]) + (hour + i) // 24
        times.append(f"{day[:-2]}{d:02d}T{(hour + i) % 24:02d}:00")
    return times


def open_meteo_forecast() -> dict[str, Any]:
    hours = _hours("2026-12-20", 72)
    n = len(hours)
    return {
        "latitude": 47.38,
        "longitude": 8.54,
        "timezone": "Europe/Zurich",
        "timezone_abbreviation": "GMT+1",
        "utc_offset_seconds": 3600,
        "elevation": 408.0,
        "current_units": {"temperature_2m": "°C", "wind_speed_10m": "km/h"},
        "current": {
            "time": "2026-12-20T11:30",
            "interval": 900,
            "temperature_2m": 3.4,
            "relative_humidity_2m": 81,
            "apparent_temperature": 0.2,
            "dew_point_2m": 0.5,
            "is_day": 1,
            "precipitation": 0.1,
            "rain": 0.1,
            "snowfall": 0.0,
            "weather_code": 61,
            "cloud_cover": 96,
            "pressure_msl": 1012.4,
            "surface_pressure": 962.1,
            "visibility": 14000.0,
            "wind_speed_10m": 11.2,
            "wind_direction_10m": 245,
            "wind_gusts_10m": 27.4,
            "uv_index": 0.4,
        },
        "hourly": {
            "time": hours,
            "temperature_2m": [2.0 + (i % 24) * 0.2 for i in range(n)],
            "apparent_temperature": [-1.0 + (i % 24) * 0.2 for i in range(n)],
            "relative_humidity_2m": [80] * n,
            "dew_point_2m": [0.4] * n,
            "precipitation_probability": [(i * 7) % 100 for i in range(n)],
            "precipitation": [0.0 if i % 5 else 0.6 for i in range(n)],
            "weather_code": [3 if i % 4 else 61 for i in range(n)],
            "pressure_msl": [1012.0 - i * 0.1 for i in range(n)],
            "cloud_cover": [90] * n,
            "visibility": [12000.0] * n,
            "wind_speed_10m": [10.0] * n,
            "wind_direction_10m": [240] * n,
            "wind_gusts_10m": [25.0] * n,
            "uv_index": [0.0] * n,
            "is_day": [1 if 8 <= (i % 24) < 17 else 0 for i in range(n)],
        },
        "daily": {
            "time": [f"2026-12-{20 + i}" for i in range(7)],
            "weather_code": [61, 3, 0, 71, 2, 45, 95],
            "temperature_2m_max": [4.1, 5.0, 6.2, 1.0, 3.3, 2.2, 7.5],
            "temperature_2m_min": [-0.5, 0.1, -2.0, -3.4, -1.1, 0.0, 2.1],
            "apparent_temperature_max": [1.0] * 7,
            "apparent_temperature_min": [-4.0] * 7,
            "sunrise": [f"2026-12-{20 + i}T08:13" for i in range(7)],
            "sunset": [f"2026-12-{20 + i}T16:44" for i in range(7)],
            "daylight_duration": [30600.0] * 7,
            "sunshine_duration": [3600.0, 7200.0, 25000.0, 0.0, 12000.0, 0.0, 5000.0],
            "uv_index_max": [0.9] * 7,
            "precipitation_sum": [2.4, 0.0, 0.0, 5.1, 0.2, 0.0, 8.0],
            "precipitation_hours": [4.0, 0.0, 0.0, 8.0, 1.0, 0.0, 3.0],
            "precipitation_probability_max": [80, 10, 0, 90, 20, 5, 70],
            "wind_speed_10m_max": [18.0] * 7,
            "wind_gusts_10m_max": [42.0] * 7,
            "wind_direction_10m_dominant": [250] * 7,
        },
    }


def open_meteo_air() -> dict[str, Any]:
    hours = _hours("2026-12-20", 96)
    n = len(hours)
    pollen = [None if i < 30 else float(i % 24) for i in range(n)]
    return {
        "latitude": 47.4,
        "longitude": 8.5,
        "timezone": "Europe/Zurich",
        "utc_offset_seconds": 3600,
        "current": {
            "time": "2026-12-20T11:00",
            "interval": 3600,
            "european_aqi": 34,
            "european_aqi_pm2_5": 34,
            "european_aqi_pm10": 20,
            "european_aqi_nitrogen_dioxide": 15,
            "european_aqi_ozone": 22,
            "european_aqi_sulphur_dioxide": 2,
            "pm10": 14.2,
            "pm2_5": 11.8,
            "carbon_monoxide": 210.0,
            "nitrogen_dioxide": 19.4,
            "sulphur_dioxide": 1.1,
            "ozone": 41.0,
            "dust": 0.0,
            "uv_index": 0.35,
            "uv_index_clear_sky": 0.8,
            "alder_pollen": 1.5,
            "birch_pollen": None,
            "grass_pollen": 0.0,
            "mugwort_pollen": None,
            "olive_pollen": None,
            "ragweed_pollen": None,
        },
        "hourly": {
            "time": hours,
            "european_aqi": [30 + i % 10 for i in range(n)],
            "pm2_5": [10.0] * n,
            "pm10": [14.0] * n,
            "nitrogen_dioxide": [18.0] * n,
            "ozone": [40.0] * n,
            "uv_index": [0.0] * n,
            "alder_pollen": pollen,
            "birch_pollen": [None] * n,
            "grass_pollen": [0.0] * n,
            "mugwort_pollen": [None] * n,
            "olive_pollen": [None] * n,
            "ragweed_pollen": [None] * n,
        },
    }


def met_norway() -> dict[str, Any]:
    series = []
    for i in range(60):
        hour = 9 + i
        day = 20 + hour // 24
        series.append(
            {
                "time": f"2026-12-{day:02d}T{hour % 24:02d}:00:00Z",
                "data": {
                    "instant": {
                        "details": {
                            "air_pressure_at_sea_level": 1011.8,
                            "air_temperature": 3.0 + i * 0.1,
                            "cloud_area_fraction": 88.0,
                            "relative_humidity": 84.0,
                            "wind_from_direction": 230.0,
                            "wind_speed": 3.5,
                        }
                    },
                    "next_1_hours": {
                        "summary": {"symbol_code": "lightrain" if i % 3 == 0 else "cloudy"},
                        "details": {"precipitation_amount": 0.3 if i % 3 == 0 else 0.0},
                    },
                },
            }
        )
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [8.5417, 47.3769, 408]},
        "properties": {
            "meta": {
                "updated_at": "2026-12-20T09:42:11Z",
                "units": {"air_temperature": "celsius", "wind_speed": "m/s"},
            },
            "timeseries": series,
        },
    }


def bright_sky_current() -> dict[str, Any]:
    return {
        "weather": {
            "source_id": 6007,
            "timestamp": "2026-12-20T10:00:00+00:00",
            "cloud_cover": 100,
            "condition": "rain",
            "dew_point": 1.2,
            "icon": "rain",
            "pressure_msl": 1009.3,
            "relative_humidity": 89,
            "temperature": 2.9,
            "visibility": 9000,
            "precipitation_60": 0.4,
            "solar_60": 0.012,
            "sunshine_60": 0,
            "wind_direction_10": 220,
            "wind_speed_10": 14.4,
            "wind_gust_speed_10": 31.7,
        },
        "sources": [
            {
                "id": 6007,
                "dwd_station_id": "01766",
                "wmo_station_id": "10315",
                "station_name": "Münster/Osnabrück",
                "observation_type": "synop",
                "lat": 52.1344,
                "lon": 7.6969,
                "height": 47.8,
                "distance": 16365.0,
            }
        ],
    }


def bright_sky_alerts() -> dict[str, Any]:
    return {
        "alerts": [
            {
                "id": 296,
                "alert_id": "2.49.0.0.276.0.DWD.PVW.1797760000000.abc",
                "status": "actual",
                "effective": "2026-12-20T08:00:00+00:00",
                "onset": "2026-12-20T09:00:00+00:00",
                "expires": "2026-12-20T18:00:00+00:00",
                "category": "met",
                "response_type": "prepare",
                "urgency": "immediate",
                "severity": "moderate",
                "certainty": "likely",
                "event_code": 52,
                "event_en": "wind gusts",
                "event_de": "STURMBÖEN",
                "headline_en": "Official WARNING of GALE-FORCE GUSTS",
                "headline_de": "Amtliche WARNUNG vor STURMBÖEN",
                "description_en": "There is a risk of gale-force gusts.",
                "description_de": "Es treten Sturmböen mit Geschwindigkeiten um 70 km/h auf.",
                "instruction_en": None,
                "instruction_de": "Achten Sie auf herabfallende Äste.",
            },
            {
                "id": 297,
                "alert_id": "expired",
                "severity": "minor",
                "event_de": "FROST",
                "headline_de": "Amtliche WARNUNG vor FROST",
                "onset": "2026-12-19T00:00:00+00:00",
                "expires": "2026-12-19T09:00:00+00:00",
            },
        ],
        "location": {
            "warn_cell_id": 805515000,
            "name": "Stadt Münster",
            "name_short": "Münster",
            "district": "Münster",
            "state": "Nordrhein-Westfalen",
            "state_short": "NW",
        },
    }


METEOALARM_ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:cap="urn:oasis:names:tc:emergency:cap:1.2">
  <id>https://feeds.meteoalarm.org/feeds/meteoalarm-legacy-atom-switzerland</id>
  <title>MeteoAlarm Switzerland</title>
  <updated>2026-12-20T09:00:00Z</updated>
  <entry>
    <id>urn:oid:2.49.0.1.756.0.2026.1</id>
    <title>Orange Wind Warning issued for Switzerland - Zürich</title>
    <link href="https://feeds.meteoalarm.org/api/v1/warnings/feeds-switzerland/abc"/>
    <updated>2026-12-20T09:00:00Z</updated>
    <cap:areaDesc>Zürich</cap:areaDesc>
    <cap:event>Wind warning level 3</cap:event>
    <cap:identifier>2.49.0.1.756.0.2026.1</cap:identifier>
    <cap:message_type>Alert</cap:message_type>
    <cap:severity>Severe</cap:severity>
    <cap:certainty>Likely</cap:certainty>
    <cap:urgency>Future</cap:urgency>
    <cap:onset>2026-12-20T15:00:00+01:00</cap:onset>
    <cap:expires>2026-12-21T06:00:00+01:00</cap:expires>
  </entry>
  <entry>
    <id>urn:oid:2.49.0.1.756.0.2026.2</id>
    <title>Yellow Snow-Ice Warning issued for Switzerland - Graubünden</title>
    <cap:areaDesc>Graubünden</cap:areaDesc>
    <cap:event>Snowfall warning level 2</cap:event>
    <cap:severity>Moderate</cap:severity>
    <cap:onset>2026-12-20T12:00:00+01:00</cap:onset>
    <cap:expires>2026-12-21T12:00:00+01:00</cap:expires>
  </entry>
  <entry>
    <id>urn:oid:2.49.0.1.756.0.2026.3</id>
    <title>Expired warning - Zürich</title>
    <cap:areaDesc>Zürich</cap:areaDesc>
    <cap:event>Frost</cap:event>
    <cap:severity>Minor</cap:severity>
    <cap:expires>2026-12-19T06:00:00+01:00</cap:expires>
  </entry>
</feed>
"""


def geocoding() -> dict[str, Any]:
    return {
        "results": [
            {
                "id": 2657896,
                "name": "Zürich",
                "latitude": 47.36667,
                "longitude": 8.55,
                "elevation": 429.0,
                "feature_code": "PPLA",
                "country_code": "CH",
                "admin1": "Zürich",
                "admin2": "Bezirk Zürich",
                "timezone": "Europe/Zurich",
                "population": 341730,
                "country": "Schweiz",
            }
        ],
        "generationtime_ms": 0.6,
    }

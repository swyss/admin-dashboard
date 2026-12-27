"""Maps provider-specific weather codes to the Home Assistant condition vocabulary."""

from __future__ import annotations

from app.models.home import WeatherCondition
from app.models.weather import Severity

# WMO weather interpretation codes (Open-Meteo)
_WMO: dict[int, WeatherCondition] = {
    2: "partlycloudy",
    3: "cloudy",
    45: "fog",
    48: "fog",
    51: "rainy",
    53: "rainy",
    55: "rainy",
    56: "snowy-rainy",
    57: "snowy-rainy",
    61: "rainy",
    63: "rainy",
    65: "pouring",
    66: "snowy-rainy",
    67: "snowy-rainy",
    71: "snowy",
    73: "snowy",
    75: "snowy",
    77: "snowy",
    80: "rainy",
    81: "rainy",
    82: "pouring",
    85: "snowy",
    86: "snowy",
    95: "lightning-rainy",
    96: "hail",
    99: "hail",
}

_BRIGHT_SKY: dict[str, WeatherCondition] = {
    "clear-day": "sunny",
    "clear-night": "clear-night",
    "partly-cloudy-day": "partlycloudy",
    "partly-cloudy-night": "partlycloudy",
    "cloudy": "cloudy",
    "fog": "fog",
    "wind": "windy",
    "rain": "rainy",
    "sleet": "snowy-rainy",
    "snow": "snowy",
    "hail": "hail",
    "thunderstorm": "lightning-rainy",
}

_SEVERITIES: dict[str, Severity] = {
    "minor": "minor",
    "moderate": "moderate",
    "severe": "severe",
    "extreme": "extreme",
}


def from_wmo(code: int | None, is_day: bool | None = True) -> WeatherCondition | None:
    if code is None:
        return None
    if code in (0, 1):
        return "clear-night" if is_day is False else "sunny"
    return _WMO.get(code, "exceptional")


def from_met_symbol(symbol: str | None) -> WeatherCondition | None:
    """MET Norway symbol_code, e.g. `clearsky_day`, `heavyrainshowersandthunder_night`."""
    if not symbol:
        return None
    base, _, variant = symbol.partition("_")
    if base == "clearsky":
        return "clear-night" if variant == "night" else "sunny"
    if base in ("fair", "partlycloudy"):
        return "partlycloudy"
    if base == "cloudy":
        return "cloudy"
    if base == "fog":
        return "fog"
    if "thunder" in base:
        return "lightning-rainy"
    if "sleet" in base:
        return "snowy-rainy"
    if "snow" in base:
        return "snowy"
    if base.startswith("heavyrain"):
        return "pouring"
    if "rain" in base:
        return "rainy"
    return "exceptional"


def from_bright_sky(icon: str | None) -> WeatherCondition | None:
    return _BRIGHT_SKY.get(icon) if icon else None


def severity(value: str | None) -> Severity:
    return _SEVERITIES.get((value or "").strip().lower(), "unknown")

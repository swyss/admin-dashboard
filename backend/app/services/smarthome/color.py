"""Colour conversions between the vendor formats and #rrggbb.

Hue uses CIE xy (+ brightness separately), SmartThings hue/saturation in 0..100,
colour temperature as mirek (Hue) or Kelvin (SmartThings, UI).
"""

from __future__ import annotations

import colorsys


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def hex_to_rgb(color: str) -> tuple[float, float, float]:
    value = color.lstrip("#")
    return tuple(int(value[i : i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def rgb_to_hex(r: float, g: float, b: float) -> str:
    return "#" + "".join(f"{round(_clamp(c) * 255):02x}" for c in (r, g, b))


def _linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _gamma(c: float) -> float:
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def hex_to_xy(color: str) -> tuple[float, float]:
    """sRGB (D65) -> CIE 1931 xy."""
    r, g, b = (_linear(c) for c in hex_to_rgb(color))
    x = r * 0.4124 + g * 0.3576 + b * 0.1805
    y = r * 0.2126 + g * 0.7152 + b * 0.0722
    z = r * 0.0193 + g * 0.1192 + b * 0.9505
    total = x + y + z
    if total == 0:
        return 0.3127, 0.3290  # white point
    return round(x / total, 4), round(y / total, 4)


def xy_to_hex(x: float, y: float) -> str:
    """CIE xy at full brightness -> sRGB, normalised so the strongest channel is 1."""
    if y <= 0:
        return "#ffffff"
    big_y = 1.0
    big_x = big_y / y * x
    big_z = big_y / y * (1 - x - y)
    r = big_x * 3.2406 - big_y * 1.5372 - big_z * 0.4986
    g = -big_x * 0.9689 + big_y * 1.8758 + big_z * 0.0415
    b = big_x * 0.0557 - big_y * 0.2040 + big_z * 1.0570
    r, g, b = (max(0.0, c) for c in (r, g, b))
    peak = max(r, g, b) or 1.0
    return rgb_to_hex(*(_gamma(c / peak) for c in (r, g, b)))


def hex_to_hs(color: str) -> tuple[float, float]:
    """#rrggbb -> (hue, saturation) in 0..100 (SmartThings colorControl)."""
    h, s, _v = colorsys.rgb_to_hsv(*hex_to_rgb(color))
    return round(h * 100, 1), round(s * 100, 1)


def hs_to_hex(hue: float, saturation: float) -> str:
    return rgb_to_hex(*colorsys.hsv_to_rgb(_clamp(hue / 100), _clamp(saturation / 100), 1.0))


def kelvin_to_mirek(kelvin: float) -> int:
    return round(1_000_000 / kelvin)


def mirek_to_kelvin(mirek: float) -> int:
    return round(1_000_000 / mirek) if mirek > 0 else 0

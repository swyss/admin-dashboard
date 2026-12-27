from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Literal

from pydantic import Field, model_validator

from .base import ApiModel

# Entity id patterns (Home Assistant style). Used to validate user input before
# it is forwarded upstream.
CALENDAR_ID = r"^calendar\.[a-z0-9_]{1,100}$"
TODO_LIST_ID = r"^todo\.[a-z0-9_]{1,100}$"
TODO_ITEM_ID = r"^[A-Za-z0-9_.:-]{1,128}$"
SENSOR_ENTITY_ID = r"^(plant|sensor)\.[a-z0-9_]{1,100}$"


class ProviderName(StrEnum):
    DEMO = "demo"
    HOME_ASSISTANT = "homeassistant"


class HomeStatus(ApiModel):
    provider: ProviderName
    connected: bool
    version: str | None = None
    location: str
    message: str | None = None


# -----------------------------------------------------------------------------
# Calendar
# -----------------------------------------------------------------------------
class Calendar(ApiModel):
    id: str
    name: str
    color: str


class CalendarEvent(ApiModel):
    id: str
    calendar_id: str
    title: str
    start: datetime
    end: datetime
    all_day: bool
    location: str | None = None
    description: str | None = None


# -----------------------------------------------------------------------------
# Todo
# -----------------------------------------------------------------------------
class TodoStatus(StrEnum):
    NEEDS_ACTION = "needs_action"
    COMPLETED = "completed"


class TodoListInfo(ApiModel):
    id: str
    name: str
    open_count: int


class TodoItem(ApiModel):
    id: str
    list_id: str
    summary: str
    status: TodoStatus
    due: date | None = None
    description: str | None = None


class TodoCreate(ApiModel):
    summary: str = Field(min_length=1, max_length=255)
    due: date | None = None
    description: str | None = Field(default=None, max_length=2000)


class TodoUpdate(ApiModel):
    summary: str | None = Field(default=None, min_length=1, max_length=255)
    status: TodoStatus | None = None

    @model_validator(mode="after")
    def _not_empty(self) -> TodoUpdate:
        if self.summary is None and self.status is None:
            raise ValueError("summary or status is required")
        return self


# -----------------------------------------------------------------------------
# Weather (condition names follow Home Assistant)
# -----------------------------------------------------------------------------
WeatherCondition = Literal[
    "clear-night",
    "cloudy",
    "exceptional",
    "fog",
    "hail",
    "lightning",
    "lightning-rainy",
    "partlycloudy",
    "pouring",
    "rainy",
    "snowy",
    "snowy-rainy",
    "sunny",
    "windy",
    "windy-variant",
]


class ForecastEntry(ApiModel):
    datetime: datetime
    condition: WeatherCondition | None = None
    temperature: float | None = None
    templow: float | None = None
    precipitation: float | None = None
    precipitation_probability: float | None = Field(default=None, ge=0, le=100)
    is_daytime: bool | None = None


class Weather(ApiModel):
    entity_id: str
    location: str
    condition: WeatherCondition | None
    temperature: float | None
    apparent_temperature: float | None = None
    humidity: float | None = None
    pressure: float | None = None
    wind_speed: float | None = None
    wind_bearing: float | None = None
    uv_index: float | None = None
    temperature_unit: str = "°C"
    wind_speed_unit: str = "km/h"
    updated_at: datetime
    daily: list[ForecastEntry]
    hourly: list[ForecastEntry]


# -----------------------------------------------------------------------------
# Plants (stored locally, optional live sensor from Home Assistant)
# -----------------------------------------------------------------------------
class PlantHealth(StrEnum):
    OK = "ok"
    THIRSTY = "thirsty"
    OVERWATERED = "overwatered"
    NEEDS_FERTILIZER = "needs_fertilizer"
    UNKNOWN = "unknown"


class PlantBase(ApiModel):
    name: str = Field(min_length=1, max_length=80)
    species: str = Field(default="", max_length=120)
    location: str = Field(default="", max_length=80)
    watering_interval_days: int = Field(ge=1, le=90)
    fertilize_interval_days: int = Field(default=30, ge=1, le=365)
    moisture_min: int = Field(default=20, ge=0, le=100)
    moisture_max: int = Field(default=60, ge=0, le=100)
    light: Literal["low", "medium", "bright", "direct"] = "medium"
    notes: str = Field(default="", max_length=2000)
    sensor_entity_id: str | None = Field(default=None, pattern=SENSOR_ENTITY_ID)

    @model_validator(mode="after")
    def _ranges(self) -> PlantBase:
        if self.moisture_min >= self.moisture_max:
            raise ValueError("moistureMin must be lower than moistureMax")
        return self


class PlantCreate(PlantBase):
    last_watered: date | None = None


class PlantUpdate(PlantBase):
    pass


class PlantSensor(ApiModel):
    moisture: float | None = None
    temperature: float | None = None
    illuminance: float | None = None
    conductivity: float | None = None
    updated_at: datetime | None = None


class Plant(PlantBase):
    id: int
    last_watered: date | None
    last_fertilized: date | None
    next_watering: date | None
    days_until_watering: int | None
    health: PlantHealth
    sensor: PlantSensor | None = None


class CareAction(ApiModel):
    action: Literal["water", "fertilize"]
    plant_id: int
    at: datetime
    by: str

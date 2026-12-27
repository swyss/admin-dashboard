"""Self-contained demo data so the home dashboard works without Home Assistant."""

from __future__ import annotations

import math
import random
import threading
import uuid
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.core.errors import not_found
from app.models.home import (
    Calendar,
    CalendarEvent,
    ForecastEntry,
    HomeStatus,
    PlantSensor,
    ProviderName,
    TodoCreate,
    TodoItem,
    TodoListInfo,
    TodoStatus,
    TodoUpdate,
    Weather,
    WeatherCondition,
)

from .provider import CALENDAR_COLORS

_CONDITIONS: list[WeatherCondition] = [
    "sunny",
    "partlycloudy",
    "cloudy",
    "rainy",
    "pouring",
    "lightning-rainy",
    "fog",
    "snowy",
]


class DemoProvider:
    def __init__(self, timezone: str, location: str, seed: int = 7) -> None:
        self._tz = ZoneInfo(timezone)
        self._location = location
        self._rand = random.Random(seed)
        self._lock = threading.Lock()
        self._calendars = [
            Calendar(id="calendar.familie", name="Familie", color=CALENDAR_COLORS[0]),
            Calendar(id="calendar.arbeit", name="Arbeit", color=CALENDAR_COLORS[1]),
            Calendar(id="calendar.abfall", name="Abfuhr", color=CALENDAR_COLORS[4]),
        ]
        self._events = self._seed_events()
        self._lists = {"todo.einkauf": "Einkauf", "todo.haushalt": "Haushalt"}
        self._items = self._seed_todos()

    # -------------------------------------------------------------------------
    async def status(self) -> HomeStatus:
        return HomeStatus(
            provider=ProviderName.DEMO,
            connected=True,
            location=self._location,
            message="Demo data (set HA_URL and HA_TOKEN to connect Home Assistant)",
        )

    async def calendars(self) -> list[Calendar]:
        return list(self._calendars)

    async def events(self, start: datetime, end: datetime, calendar_ids: list[str] | None) -> list[CalendarEvent]:
        return sorted(
            (
                e
                for e in self._events
                if e.end > start and e.start < end and (not calendar_ids or e.calendar_id in calendar_ids)
            ),
            key=lambda e: e.start,
        )

    async def todo_lists(self) -> list[TodoListInfo]:
        with self._lock:
            return [
                TodoListInfo(
                    id=lid,
                    name=name,
                    open_count=sum(i.list_id == lid and i.status is TodoStatus.NEEDS_ACTION for i in self._items),
                )
                for lid, name in self._lists.items()
            ]

    async def todo_items(self, list_id: str) -> list[TodoItem]:
        self._require_list(list_id)
        with self._lock:
            return [i.model_copy() for i in self._items if i.list_id == list_id]

    async def add_todo(self, list_id: str, data: TodoCreate) -> TodoItem:
        self._require_list(list_id)
        item = TodoItem(
            id=uuid.uuid4().hex,
            list_id=list_id,
            summary=data.summary,
            status=TodoStatus.NEEDS_ACTION,
            due=data.due,
            description=data.description,
        )
        with self._lock:
            self._items.append(item)
        return item.model_copy()

    async def update_todo(self, list_id: str, item_id: str, data: TodoUpdate) -> TodoItem:
        with self._lock:
            item = self._find(list_id, item_id)
            if data.summary is not None:
                item.summary = data.summary
            if data.status is not None:
                item.status = data.status
            return item.model_copy()

    async def delete_todo(self, list_id: str, item_id: str) -> None:
        with self._lock:
            self._items.remove(self._find(list_id, item_id))

    async def weather(self) -> Weather:
        now = datetime.now(self._tz)
        hour = now.hour + now.minute / 60
        # Day/night temperature curve with a slow drifting component
        base = 6 + 5 * math.sin((now.timetuple().tm_yday / 365) * 2 * math.pi - 1.8)
        current = round(base + 4 * math.sin((hour - 9) / 24 * 2 * math.pi), 1)
        day_index = now.toordinal()
        condition = _CONDITIONS[day_index % 4]
        if condition == "sunny" and not 7 <= now.hour < 18:
            condition = "clear-night"
        daily = []
        for i in range(7):
            day = (now + timedelta(days=i)).replace(hour=12, minute=0, second=0, microsecond=0)
            rnd = random.Random(day_index + i)
            cond = _CONDITIONS[(day_index + i) % len(_CONDITIONS)]
            hi = round(base + 3 + rnd.uniform(-2, 3), 1)
            wet = cond in ("rainy", "pouring", "lightning-rainy", "snowy")
            daily.append(
                ForecastEntry(
                    datetime=day,
                    condition=cond,
                    temperature=hi,
                    templow=round(hi - rnd.uniform(4, 9), 1),
                    precipitation=round(rnd.uniform(1, 12), 1) if wet else 0.0,
                    precipitation_probability=round(rnd.uniform(55, 95)) if wet else round(rnd.uniform(0, 25)),
                )
            )
        hourly = []
        for i in range(24):
            ts = (now + timedelta(hours=i)).replace(minute=0, second=0, microsecond=0)
            h = ts.hour
            hourly.append(
                ForecastEntry(
                    datetime=ts,
                    condition=("clear-night" if condition == "sunny" else condition) if not 7 <= h < 18 else condition,
                    temperature=round(base + 4 * math.sin((h - 9) / 24 * 2 * math.pi), 1),
                    precipitation_probability=round(abs(math.sin((i + day_index) / 5)) * 60),
                    is_daytime=7 <= h < 18,
                )
            )
        return Weather(
            entity_id="weather.demo",
            location=self._location,
            condition=condition,
            temperature=current,
            apparent_temperature=round(current - 1.5, 1),
            humidity=round(55 + 20 * math.sin(hour / 24 * math.pi)),
            pressure=1016.0,
            wind_speed=round(8 + 6 * abs(math.sin(hour)), 1),
            wind_bearing=225,
            uv_index=round(max(0.0, 4 * math.sin((hour - 6) / 12 * math.pi)), 1),
            updated_at=now,
            daily=daily,
            hourly=hourly,
        )

    async def plant_sensors(self, entity_ids: list[str]) -> dict[str, PlantSensor]:
        now = datetime.now(UTC)
        result = {}
        for entity_id in entity_ids:
            # Stable pseudo-random reading per entity, slowly varying over the day
            seed = sum(map(ord, entity_id))
            moisture = 15 + (seed * 7) % 55 + 3 * math.sin(now.timestamp() / 3600 + seed)
            result[entity_id] = PlantSensor(
                moisture=round(moisture, 1),
                temperature=round(20 + (seed % 5) + math.sin(now.timestamp() / 7200), 1),
                illuminance=float(800 + (seed * 37) % 9000),
                conductivity=float(300 + seed % 900),
                updated_at=now,
            )
        return result

    async def close(self) -> None:
        return None

    # -------------------------------------------------------------------------
    def _require_list(self, list_id: str) -> None:
        if list_id not in self._lists:
            raise not_found("Todo list")

    def _find(self, list_id: str, item_id: str) -> TodoItem:
        self._require_list(list_id)
        item = next((i for i in self._items if i.list_id == list_id and i.id == item_id), None)
        if item is None:
            raise not_found("Todo item")
        return item

    def _seed_events(self) -> list[CalendarEvent]:
        today = datetime.now(self._tz).date()
        start_month = today.replace(day=1)
        spec = [
            # (calendar, title, day offset from month start, start hour, duration h, all_day, location)
            ("calendar.familie", "Elternabend", 3, 19, 2, False, "Schulhaus"),
            ("calendar.familie", "Geburtstag Mia", 9, 0, 0, True, None),
            ("calendar.familie", "Zahnarzt", 13, 10, 1, False, "Praxis Dr. Keller"),
            ("calendar.familie", "Wochenende Engadin", 18, 0, 0, True, "Pontresina"),
            ("calendar.familie", "Wochenende Engadin", 19, 0, 0, True, "Pontresina"),
            ("calendar.arbeit", "Sprint Review", 5, 14, 1, False, "Teams"),
            ("calendar.arbeit", "Release 2.4", 12, 9, 3, False, None),
            ("calendar.arbeit", "Retro", 19, 15, 1, False, "Raum Rigi"),
            ("calendar.arbeit", "Kundentermin", 24, 10, 2, False, "Bern"),
            ("calendar.abfall", "Karton", 7, 0, 0, True, None),
            ("calendar.abfall", "Grüngut", 14, 0, 0, True, None),
            ("calendar.abfall", "Papier", 21, 0, 0, True, None),
            ("calendar.abfall", "Grüngut", 28, 0, 0, True, None),
        ]
        events = []
        for i, (cal, title, offset, hour, duration, all_day, location) in enumerate(spec):
            day = start_month + timedelta(days=offset)
            if all_day:
                start = datetime.combine(day, time.min, self._tz)
                end = start + timedelta(days=1)
            else:
                start = datetime.combine(day, time(hour), self._tz)
                end = start + timedelta(hours=duration)
            events.append(
                CalendarEvent(
                    id=f"evt-{i}",
                    calendar_id=cal,
                    title=title,
                    start=start,
                    end=end,
                    all_day=all_day,
                    location=location,
                )
            )
        # Today's events so the agenda is never empty
        events.append(
            CalendarEvent(
                id="evt-today-1",
                calendar_id="calendar.arbeit",
                title="Daily Stand-up",
                start=datetime.combine(today, time(9), self._tz),
                end=datetime.combine(today, time(9, 15), self._tz),
                all_day=False,
            )
        )
        events.append(
            CalendarEvent(
                id="evt-today-2",
                calendar_id="calendar.familie",
                title="Training Leo",
                start=datetime.combine(today, time(18), self._tz),
                end=datetime.combine(today, time(19, 30), self._tz),
                all_day=False,
                location="Sporthalle",
            )
        )
        return events

    def _seed_todos(self) -> list[TodoItem]:
        today = date.today()
        spec = [
            ("todo.einkauf", "Milch", None, False),
            ("todo.einkauf", "Brot", None, False),
            ("todo.einkauf", "Kaffeebohnen", None, False),
            ("todo.einkauf", "Äpfel", None, True),
            ("todo.haushalt", "Filter Dunstabzug wechseln", today - timedelta(days=2), False),
            ("todo.haushalt", "Velo-Service buchen", today + timedelta(days=5), False),
            ("todo.haushalt", "Steuererklärung", today + timedelta(days=20), False),
            ("todo.haushalt", "Fenster putzen", None, True),
        ]
        return [
            TodoItem(
                id=f"item-{i}",
                list_id=lid,
                summary=summary,
                due=due,
                status=TodoStatus.COMPLETED if done else TodoStatus.NEEDS_ACTION,
            )
            for i, (lid, summary, due, done) in enumerate(spec)
        ]

"""Home Assistant REST API provider.

Uses a long-lived access token. The base URL comes from configuration only
(never from user input), entity ids are validated by the API layer.
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import UTC, date, datetime
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from app.core.errors import AppError, not_found, upstream_error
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
)

from .provider import CALENDAR_COLORS

logger = logging.getLogger(__name__)

WEATHER_CACHE_SECONDS = 120
RETRY_DELAYS = (0.3, 1.0)


def _float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class HomeAssistantProvider:
    def __init__(
        self,
        base_url: str,
        token: str,
        *,
        timezone: str,
        location: str,
        weather_entity: str | None = None,
        timeout: float = 10.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._tz = ZoneInfo(timezone)
        self._location = location
        self._weather_entity = weather_entity
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            timeout=timeout,
            transport=transport,
            follow_redirects=False,
        )
        self._weather_cache: tuple[float, Weather] | None = None

    async def close(self) -> None:
        await self._client.aclose()

    # -------------------------------------------------------------------------
    # HTTP helpers (retry on transport errors and 5xx for idempotent reads)
    # -------------------------------------------------------------------------
    async def _request(self, method: str, path: str, *, retry: bool = True, **kwargs: Any) -> Any:
        attempts = len(RETRY_DELAYS) + 1 if retry else 1
        for attempt in range(attempts):
            try:
                response = await self._client.request(method, path, **kwargs)
            except httpx.TransportError as exc:
                logger.warning("Home Assistant request failed (%s %s): %s", method, path, type(exc).__name__)
                if attempt + 1 < attempts:
                    await asyncio.sleep(RETRY_DELAYS[attempt])
                    continue
                raise upstream_error("Home Assistant not reachable") from exc
            if response.status_code >= 500 and attempt + 1 < attempts:
                await asyncio.sleep(RETRY_DELAYS[attempt])
                continue
            if response.status_code == 401:
                raise upstream_error("Home Assistant rejected the access token")
            if response.status_code == 404:
                raise not_found("Home Assistant entity")
            if response.status_code >= 400:
                logger.warning("Home Assistant %s %s -> %s", method, path, response.status_code)
                raise upstream_error(f"Home Assistant error ({response.status_code})")
            return response.json() if response.content else None
        raise upstream_error()  # pragma: no cover

    async def _service(self, domain: str, service: str, data: dict[str, Any], *, response: bool = False) -> Any:
        path = f"/api/services/{domain}/{service}" + ("?return_response" if response else "")
        result = await self._request("POST", path, json=data, retry=False)
        return result.get("service_response", {}) if response and isinstance(result, dict) else result

    async def _states(self, domain: str) -> list[dict[str, Any]]:
        states = await self._request("GET", "/api/states")
        return [s for s in states if str(s.get("entity_id", "")).startswith(f"{domain}.")]

    # -------------------------------------------------------------------------
    # Status
    # -------------------------------------------------------------------------
    async def status(self) -> HomeStatus:
        try:
            config = await self._request("GET", "/api/config", retry=False)
            return HomeStatus(
                provider=ProviderName.HOME_ASSISTANT,
                connected=True,
                version=config.get("version"),
                location=config.get("location_name") or self._location,
            )
        except AppError as exc:
            return HomeStatus(
                provider=ProviderName.HOME_ASSISTANT, connected=False, location=self._location, message=exc.message
            )

    # -------------------------------------------------------------------------
    # Calendar
    # -------------------------------------------------------------------------
    async def calendars(self) -> list[Calendar]:
        items = await self._request("GET", "/api/calendars")
        return [
            Calendar(
                id=c["entity_id"], name=c.get("name") or c["entity_id"], color=CALENDAR_COLORS[i % len(CALENDAR_COLORS)]
            )
            for i, c in enumerate(sorted(items, key=lambda c: c["entity_id"]))
        ]

    async def events(self, start: datetime, end: datetime, calendar_ids: list[str] | None) -> list[CalendarEvent]:
        ids = calendar_ids or [c.id for c in await self.calendars()]
        params = {"start": start.isoformat(), "end": end.isoformat()}
        results = await asyncio.gather(*(self._request("GET", f"/api/calendars/{cid}", params=params) for cid in ids))
        events = [
            self._event(cid, raw, i)
            for cid, raw_list in zip(ids, results, strict=True)
            for i, raw in enumerate(raw_list)
        ]
        return sorted(events, key=lambda e: e.start)

    def _parse_when(self, value: dict[str, str]) -> tuple[datetime, bool]:
        if "dateTime" in value:
            parsed = datetime.fromisoformat(value["dateTime"])
            return (parsed if parsed.tzinfo else parsed.replace(tzinfo=self._tz)), False
        return datetime.combine(date.fromisoformat(value["date"]), datetime.min.time(), self._tz), True

    def _event(self, calendar_id: str, raw: dict[str, Any], index: int) -> CalendarEvent:
        start, all_day = self._parse_when(raw["start"])
        end, _ = self._parse_when(raw["end"])
        uid = raw.get("uid") or f"{start.isoformat()}-{index}"
        return CalendarEvent(
            id=f"{calendar_id}:{uid}{':' + raw['recurrence_id'] if raw.get('recurrence_id') else ''}",
            calendar_id=calendar_id,
            title=raw.get("summary") or "",
            start=start,
            end=end,
            all_day=all_day,
            location=raw.get("location") or None,
            description=raw.get("description") or None,
        )

    # -------------------------------------------------------------------------
    # Todo (todo.* entities, services todo.get_items / add_item / update_item / remove_item)
    # -------------------------------------------------------------------------
    async def todo_lists(self) -> list[TodoListInfo]:
        return [
            TodoListInfo(
                id=s["entity_id"],
                name=s.get("attributes", {}).get("friendly_name") or s["entity_id"],
                open_count=int(_float(s.get("state")) or 0),
            )
            for s in await self._states("todo")
        ]

    async def todo_items(self, list_id: str) -> list[TodoItem]:
        response = await self._service("todo", "get_items", {"entity_id": list_id}, response=True)
        raw_items = response.get(list_id, {}).get("items", [])
        return [
            TodoItem(
                id=i.get("uid") or i["summary"],
                list_id=list_id,
                summary=i["summary"],
                status=TodoStatus(i.get("status", "needs_action")),
                due=date.fromisoformat(str(i["due"])[:10]) if i.get("due") else None,
                description=i.get("description"),
            )
            for i in raw_items
        ]

    async def add_todo(self, list_id: str, data: TodoCreate) -> TodoItem:
        payload: dict[str, Any] = {"entity_id": list_id, "item": data.summary}
        if data.due:
            payload["due_date"] = data.due.isoformat()
        if data.description:
            payload["description"] = data.description
        await self._service("todo", "add_item", payload)
        # HA does not return the created item: re-read and pick the newest match
        matches = [i for i in await self.todo_items(list_id) if i.summary == data.summary]
        if not matches:
            raise upstream_error("Created item not found in Home Assistant")
        return matches[-1]

    async def update_todo(self, list_id: str, item_id: str, data: TodoUpdate) -> TodoItem:
        payload: dict[str, Any] = {"entity_id": list_id, "item": item_id}
        if data.summary is not None:
            payload["rename"] = data.summary
        if data.status is not None:
            payload["status"] = data.status.value
        await self._service("todo", "update_item", payload)
        item = next((i for i in await self.todo_items(list_id) if i.id == item_id), None)
        if item is None:
            raise not_found("Todo item")
        return item

    async def delete_todo(self, list_id: str, item_id: str) -> None:
        await self._service("todo", "remove_item", {"entity_id": list_id, "item": item_id})

    # -------------------------------------------------------------------------
    # Weather (state + weather.get_forecasts)
    # -------------------------------------------------------------------------
    async def weather(self) -> Weather:
        if self._weather_cache and time.monotonic() - self._weather_cache[0] < WEATHER_CACHE_SECONDS:
            return self._weather_cache[1]

        entity_id = self._weather_entity
        if entity_id:
            state = await self._request("GET", f"/api/states/{entity_id}")
        else:
            candidates = await self._states("weather")
            if not candidates:
                raise not_found("Weather entity")
            state = candidates[0]
            entity_id = state["entity_id"]

        forecasts = {}
        for kind in ("daily", "hourly"):
            try:
                response = await self._service(
                    "weather", "get_forecasts", {"entity_id": entity_id, "type": kind}, response=True
                )
                forecasts[kind] = response.get(entity_id, {}).get("forecast", [])
            except AppError:
                forecasts[kind] = []  # not every integration supports both types

        attrs = state.get("attributes", {})
        weather = Weather(
            entity_id=entity_id,
            location=attrs.get("friendly_name") or self._location,
            condition=state.get("state") if state.get("state") not in ("unavailable", "unknown") else None,
            temperature=_float(attrs.get("temperature")),
            apparent_temperature=_float(attrs.get("apparent_temperature")),
            humidity=_float(attrs.get("humidity")),
            pressure=_float(attrs.get("pressure")),
            wind_speed=_float(attrs.get("wind_speed")),
            wind_bearing=_float(attrs.get("wind_bearing")),
            uv_index=_float(attrs.get("uv_index")),
            temperature_unit=attrs.get("temperature_unit", "°C"),
            wind_speed_unit=attrs.get("wind_speed_unit", "km/h"),
            updated_at=datetime.fromisoformat(state["last_updated"])
            if state.get("last_updated")
            else datetime.now(UTC),
            daily=[self._forecast(f) for f in forecasts["daily"][:7]],
            hourly=[self._forecast(f) for f in forecasts["hourly"][:24]],
        )
        self._weather_cache = (time.monotonic(), weather)
        return weather

    @staticmethod
    def _forecast(raw: dict[str, Any]) -> ForecastEntry:
        return ForecastEntry(
            datetime=datetime.fromisoformat(raw["datetime"]),
            condition=raw.get("condition"),
            temperature=_float(raw.get("temperature")),
            templow=_float(raw.get("templow")),
            precipitation=_float(raw.get("precipitation")),
            precipitation_probability=_float(raw.get("precipitation_probability")),
            is_daytime=raw.get("is_daytime"),
        )

    # -------------------------------------------------------------------------
    # Plant sensors: plant.* (attributes) or sensor.* (state = moisture %)
    # -------------------------------------------------------------------------
    async def plant_sensors(self, entity_ids: list[str]) -> dict[str, PlantSensor]:
        async def read(entity_id: str) -> tuple[str, PlantSensor | None]:
            try:
                state = await self._request("GET", f"/api/states/{entity_id}", retry=False)
            except AppError:
                return entity_id, None  # a broken sensor must not break the plant list
            attrs = state.get("attributes", {})
            updated = datetime.fromisoformat(state["last_updated"]) if state.get("last_updated") else None
            if entity_id.startswith("plant."):
                return entity_id, PlantSensor(
                    moisture=_float(attrs.get("moisture")),
                    temperature=_float(attrs.get("temperature")),
                    illuminance=_float(attrs.get("illuminance") or attrs.get("brightness")),
                    conductivity=_float(attrs.get("conductivity")),
                    updated_at=updated,
                )
            return entity_id, PlantSensor(moisture=_float(state.get("state")), updated_at=updated)

        pairs = await asyncio.gather(*(read(e) for e in set(entity_ids)))
        return {k: v for k, v in pairs if v is not None}

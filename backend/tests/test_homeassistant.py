from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from app.core.errors import AppError
from app.models.home import TodoCreate, TodoStatus, TodoUpdate
from app.services.home.homeassistant import HomeAssistantProvider

TOKEN = "test-token"


class FakeHomeAssistant:
    """Minimal fake of the Home Assistant REST API."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.todos: dict[str, list[dict[str, Any]]] = {
            "todo.shopping": [{"uid": "a1", "summary": "Milk", "status": "needs_action"}]
        }

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.headers.get("authorization") != f"Bearer {TOKEN}":
            return httpx.Response(401)
        path = request.url.path
        body = json.loads(request.content) if request.content else {}

        if path == "/api/config":
            return httpx.Response(200, json={"version": "2026.12.1", "location_name": "Home"})
        if path == "/api/calendars":
            return httpx.Response(200, json=[{"entity_id": "calendar.family", "name": "Family"}])
        if path == "/api/calendars/calendar.family":
            return httpx.Response(
                200,
                json=[
                    {
                        "summary": "Dentist",
                        "start": {"dateTime": "2026-12-10T10:00:00+01:00"},
                        "end": {"dateTime": "2026-12-10T11:00:00+01:00"},
                        "uid": "u1",
                        "location": "Town",
                    },
                    {"summary": "Holiday", "start": {"date": "2026-12-24"}, "end": {"date": "2026-12-27"}, "uid": "u2"},
                ],
            )
        if path == "/api/states":
            return httpx.Response(
                200,
                json=[
                    {"entity_id": "todo.shopping", "state": "1", "attributes": {"friendly_name": "Shopping"}},
                    {
                        "entity_id": "weather.home",
                        "state": "rainy",
                        "attributes": {"temperature": 4.5, "humidity": 80, "friendly_name": "Home"},
                        "last_updated": "2026-12-12T08:00:00+00:00",
                    },
                    {"entity_id": "light.kitchen", "state": "on", "attributes": {}},
                ],
            )
        if path == "/api/states/plant.ficus":
            return httpx.Response(
                200,
                json={
                    "entity_id": "plant.ficus",
                    "state": "problem",
                    "attributes": {"moisture": 12, "temperature": 21.5, "illuminance": 900},
                },
            )
        if path == "/api/states/sensor.broken":
            return httpx.Response(404)
        if path == "/api/services/todo/get_items" and "return_response" in request.url.query.decode():
            items = self.todos[body["entity_id"]]
            return httpx.Response(
                200, json={"changed_states": [], "service_response": {body["entity_id"]: {"items": items}}}
            )
        if path == "/api/services/todo/add_item":
            self.todos[body["entity_id"]].append(
                {"uid": "b2", "summary": body["item"], "status": "needs_action", "due": body.get("due_date")}
            )
            return httpx.Response(200, json=[])
        if path == "/api/services/todo/update_item":
            for item in self.todos[body["entity_id"]]:
                if item["uid"] == body["item"]:
                    item["status"] = body.get("status", item["status"])
            return httpx.Response(200, json=[])
        if path == "/api/services/weather/get_forecasts":
            if body["type"] == "hourly":
                return httpx.Response(400)  # integration supports daily only
            return httpx.Response(
                200,
                json={
                    "changed_states": [],
                    "service_response": {
                        "weather.home": {
                            "forecast": [
                                {
                                    "datetime": "2026-12-13T12:00:00+00:00",
                                    "condition": "snowy",
                                    "temperature": 2,
                                    "templow": -3,
                                    "precipitation_probability": 70,
                                }
                            ]
                        }
                    },
                },
            )
        return httpx.Response(404)


def provider(fake: FakeHomeAssistant, token: str = TOKEN) -> HomeAssistantProvider:
    return HomeAssistantProvider(
        "http://ha.local:8123",
        token,
        timezone="Europe/Zurich",
        location="Fallback",
        transport=httpx.MockTransport(fake),
    )


async def test_status_and_auth_error() -> None:
    fake = FakeHomeAssistant()
    status = await provider(fake).status()
    assert status.connected and status.version == "2026.12.1"
    bad = await provider(fake, token="wrong").status()
    assert not bad.connected and "token" in (bad.message or "")


async def test_calendar_events_parsing() -> None:
    p = provider(FakeHomeAssistant())
    events = await p.events(datetime(2026, 12, 1, tzinfo=UTC), datetime(2026, 12, 31, tzinfo=UTC), None)
    assert [e.title for e in events] == ["Dentist", "Holiday"]
    assert events[0].id == "calendar.family:u1" and not events[0].all_day
    assert events[1].all_day and events[1].start.tzinfo is not None


async def test_todo_roundtrip() -> None:
    fake = FakeHomeAssistant()
    p = provider(fake)
    lists = await p.todo_lists()
    assert [(lst.id, lst.name, lst.open_count) for lst in lists] == [("todo.shopping", "Shopping", 1)]
    added = await p.add_todo("todo.shopping", TodoCreate(summary="Bread"))
    assert added.id == "b2"
    add_request = next(r for r in fake.requests if r.url.path.endswith("add_item"))
    assert json.loads(add_request.content) == {"entity_id": "todo.shopping", "item": "Bread"}
    updated = await p.update_todo("todo.shopping", "a1", TodoUpdate(status=TodoStatus.COMPLETED))
    assert updated.status is TodoStatus.COMPLETED


async def test_weather_uses_state_and_daily_forecast() -> None:
    weather = await provider(FakeHomeAssistant()).weather()
    assert weather.entity_id == "weather.home" and weather.condition == "rainy" and weather.temperature == 4.5
    assert len(weather.daily) == 1 and weather.daily[0].templow == -3
    assert weather.hourly == []


async def test_plant_sensors_skip_broken_entities() -> None:
    sensors = await provider(FakeHomeAssistant()).plant_sensors(["plant.ficus", "sensor.broken"])
    assert set(sensors) == {"plant.ficus"} and sensors["plant.ficus"].moisture == 12


async def test_unreachable_home_assistant_maps_to_502() -> None:
    def fail(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    p = HomeAssistantProvider(
        "http://ha.local", TOKEN, timezone="UTC", location="x", transport=httpx.MockTransport(fail)
    )
    with pytest.raises(AppError) as err:
        await p.calendars()
    assert err.value.status_code == 502

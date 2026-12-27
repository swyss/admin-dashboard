"""Calendar: file format, series expansion (DST), exceptions, iCalendar export and API."""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterator
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from app.context import AppContext
from app.main import create_app
from app.models.calendar import Appointment, EventInput, Recurrence
from app.services.calendar import Window, expand, from_file, to_file, to_ics
from fastapi.testclient import TestClient
from pydantic import ValidationError

from tests.conftest import ADMIN, VIEWER, XHR, login, make_context, make_settings

TZ = ZoneInfo("Europe/Zurich")
API = "/api/v1/calendar"


def window(start: str, end: str) -> Window:
    return Window(
        dt.datetime.combine(dt.date.fromisoformat(start), dt.time(), TZ),
        dt.datetime.combine(dt.date.fromisoformat(end), dt.time(), TZ),
    )


def event(**fields: Any) -> Appointment:
    return Appointment(id="abcd1234", path="events/x.md", **fields)


# -----------------------------------------------------------------------------
# Model and file format
# -----------------------------------------------------------------------------
def test_validation() -> None:
    ok = {"title": "A", "start": "2026-12-24T10:00:00+01:00", "end": "2026-12-24T11:00:00+01:00"}
    EventInput(**ok)
    bad: list[dict[str, Any]] = [
        {**ok, "end": "2026-12-24T09:00:00+01:00"},  # end before start
        {**ok, "start": "2026-12-24T10:00:00"},  # no offset
        {**ok, "all_day": True},  # all-day needs dates
        {"title": "A", "all_day": True, "start": "2026-12-24", "end": "2026-12-24"},  # empty
        {"title": "A", "all_day": True, "start": "2026-01-01", "end": "2027-06-01"},  # > 1 year
        {**ok, "repeat": {"freq": "weekly", "until": "2026-12-01"}},  # ends before start
        {**ok, "repeat": {"freq": "daily", "weekdays": ["MO"]}},
        {**ok, "repeat": {"freq": "daily", "count": 3, "until": "2027-01-01"}},
        {**ok, "title": " "},
        {**ok, "color": "red; background:url(x)"},
    ]
    for fields in bad:
        with pytest.raises(ValidationError):
            EventInput(**fields)


def test_file_round_trip_with_inclusive_all_day_end() -> None:
    data = EventInput(
        title="Skiferien",
        all_day=True,
        start="2027-02-08",
        end="2027-02-13",
        location="Arosa",
        description="Skipass abholen",
        repeat=Recurrence(freq="yearly", count=3),
        exdates=[dt.date(2028, 2, 8)],
    )
    text = to_file("abcd1234", data)
    assert "start: '2027-02-08'" in text or "start: 2027-02-08" in text
    assert "end: '2027-02-12'" in text or "end: 2027-02-12" in text  # last day, inclusive
    back = from_file("events/2027/2027-02-08-skiferien-abcd1234.md", text)
    assert (back.start, back.end, back.all_day) == ("2027-02-08", "2027-02-13", True)
    assert back.repeat == data.repeat and back.exdates == [dt.date(2028, 2, 8)]
    assert back.description == "Skipass abholen"

    timed = EventInput(title="Zahnarzt", start="2026-12-29T09:30:00+01:00", end="2026-12-29T10:15:00+01:00")
    again = from_file("events/2026/x-abcd1234.md", to_file("abcd1234", timed))
    assert (again.start, again.end, again.all_day) == ("2026-12-29T09:30:00+01:00", "2026-12-29T10:15:00+01:00", False)


def test_hand_written_file_without_id() -> None:
    text = "---\ntitle: Geburtstag Mia\nstart: 2027-03-14\n---\n"
    parsed = from_file("events/2027/2027-03-14-geburtstag-mia-ff00ff00.md", text)
    assert parsed.id == "ff00ff00" and parsed.all_day and parsed.end == "2027-03-15"


# -----------------------------------------------------------------------------
# Series
# -----------------------------------------------------------------------------
def test_weekly_series_keeps_wall_time_across_dst() -> None:
    meeting = event(
        title="Team",
        start="2027-03-22T10:00:00+01:00",
        end="2027-03-22T11:00:00+01:00",
        repeat=Recurrence(freq="weekly", weekdays=["MO", "WE"]),
    )
    starts = [s for s, _ in expand(meeting, window("2027-03-22", "2027-04-01"), TZ)]
    # Daylight saving time starts on 28.03.2027: still 10:00 local, offset +02:00
    assert starts == [
        "2027-03-22T10:00:00+01:00",
        "2027-03-24T10:00:00+01:00",
        "2027-03-29T10:00:00+02:00",
        "2027-03-31T10:00:00+02:00",
    ]


def test_exdates_count_until_and_overlap() -> None:
    daily = event(
        title="Medikament",
        start="2026-12-01T08:00:00+01:00",
        end="2026-12-01T08:15:00+01:00",
        repeat=Recurrence(freq="daily", count=5),
        exdates=[dt.date(2026, 12, 3)],
    )
    days = [s[:10] for s, _ in expand(daily, window("2026-11-01", "2027-01-01"), TZ)]
    assert days == ["2026-12-01", "2026-12-02", "2026-12-04", "2026-12-05"]

    monthly = event(
        title="Papier",
        all_day=True,
        start="2026-12-30",
        end="2026-12-31",
        repeat=Recurrence(freq="monthly", interval=2, until=dt.date(2027, 6, 30)),
    )
    assert [s for s, _ in expand(monthly, window("2026-12-01", "2027-12-01"), TZ)] == [
        "2026-12-30",
        "2027-04-30",  # 30.02. does not exist (rrule skips it)
        "2027-06-30",
    ]

    trip = event(title="Ferien", all_day=True, start="2027-01-28", end="2027-02-04")
    # Starts before the window but overlaps it
    assert expand(trip, window("2027-02-01", "2027-03-01"), TZ) == [("2027-01-28", "2027-02-04")]
    assert expand(trip, window("2027-02-04", "2027-03-01"), TZ) == []  # end is exclusive


def test_ics_export() -> None:
    items = [
        event(
            title="Team; Planung, Q1",
            start="2027-01-04T10:00:00+01:00",
            end="2027-01-04T11:00:00+01:00",
            description="Zeile 1\nZeile 2 " + "x" * 120,
            repeat=Recurrence(freq="weekly", weekdays=["MO"], until=dt.date(2027, 3, 1)),
            exdates=[dt.date(2027, 1, 11)],
        ),
        event(title="Weihnachten", all_day=True, start="2027-12-24", end="2027-12-26"),
    ]
    ics = to_ics(items, TZ, now=dt.datetime(2026, 12, 26, tzinfo=dt.UTC))
    lines = ics.split("\r\n")
    assert lines[0] == "BEGIN:VCALENDAR" and ics.endswith("END:VCALENDAR\r\n")
    assert all(len(line.encode()) <= 75 for line in lines)
    unfolded = ics.replace("\r\n ", "")
    assert "SUMMARY:Team\\; Planung\\, Q1" in unfolded
    assert "DESCRIPTION:Zeile 1\\nZeile 2 " in unfolded
    assert "DTSTART;TZID=Europe/Zurich:20270104T100000" in unfolded
    assert "RRULE:FREQ=WEEKLY;INTERVAL=1;UNTIL=20270301T235959Z;BYDAY=MO" in unfolded
    assert "EXDATE;TZID=Europe/Zurich:20270111T100000" in unfolded
    assert "DTSTART;VALUE=DATE:20271224" in unfolded and "DTEND;VALUE=DATE:20271226" in unfolded


# -----------------------------------------------------------------------------
# API
# -----------------------------------------------------------------------------
@pytest.fixture
def app_client() -> Iterator[tuple[TestClient, AppContext]]:
    settings = make_settings()
    ctx = make_context(settings)
    with TestClient(create_app(settings, ctx, start_simulator=False)) as client:
        login(client, ADMIN)
        yield client, ctx


def test_crud_series_exception_and_roles(app_client: tuple[TestClient, AppContext]) -> None:
    client, ctx = app_client
    body = {
        "title": "Yoga",
        "start": "2027-01-05T18:00:00+01:00",
        "end": "2027-01-05T19:00:00+01:00",
        "location": "Studio",
        "repeat": {"freq": "weekly", "count": 4},
    }
    created = client.post(f"{API}/events", json=body, headers=XHR)
    assert created.status_code == 201, created.text
    event_id = created.json()["id"]
    assert created.json()["path"].startswith("events/2027/2027-01-05-yoga-")

    agenda = client.get(API, params={"start": "2027-01-01", "end": "2027-02-01", "home": "false"}).json()
    yoga = [e for e in agenda["events"] if e["eventId"] == event_id]
    assert [e["start"][:10] for e in yoga] == ["2027-01-05", "2027-01-12", "2027-01-19", "2027-01-26"]
    assert yoga[0]["recurring"] and yoga[0]["id"] == f"{event_id}@2027-01-05T18:00:00+01:00"

    # Skip one occurrence, then move the series (new path, old file gone)
    assert (
        client.delete(f"{API}/events/{event_id}", params={"occurrence": "2027-01-12"}, headers=XHR).status_code == 204
    )
    moved = client.put(
        f"{API}/events/{event_id}", json={**body, "title": "Yoga Plus", "exdates": ["2027-01-12"]}, headers=XHR
    )
    assert moved.status_code == 200 and "yoga-plus" in moved.json()["path"]
    agenda = client.get(API, params={"start": "2027-01-01", "end": "2027-02-01", "home": "false"}).json()
    assert [e["start"][:10] for e in agenda["events"] if e["eventId"] == event_id] == [
        "2027-01-05",
        "2027-01-19",
        "2027-01-26",
    ]
    assert len([p for p in ctx.repos.get("calendar").list_files() if event_id in p]) == 1

    ics = client.get(f"{API}/export.ics")
    assert ics.headers["content-type"].startswith("text/calendar") and "SUMMARY:Yoga Plus" in ics.text

    login(client, VIEWER)
    assert client.get(f"{API}/events/{event_id}").status_code == 200
    assert client.post(f"{API}/events", json=body, headers=XHR).status_code == 403
    assert client.delete(f"{API}/events/{event_id}", headers=XHR).status_code == 403
    login(client, ADMIN)
    assert client.delete(f"{API}/events/{event_id}", headers=XHR).status_code == 204
    assert client.get(f"{API}/events/{event_id}").status_code == 404


def test_agenda_combines_tasks_and_home(app_client: tuple[TestClient, AppContext]) -> None:
    client, _ctx = app_client
    today = dt.datetime.now(TZ).date()
    lists = client.get("/api/v1/tasks").json()
    slug = (
        lists[0]["slug"] if lists else client.post("/api/v1/tasks", json={"title": "Test"}, headers=XHR).json()["slug"]
    )
    for text, due in (("Überfällig", today - dt.timedelta(days=3)), ("Morgen", today + dt.timedelta(days=1))):
        client.post(f"/api/v1/tasks/{slug}/items", json={"text": text, "due": due.isoformat()}, headers=XHR)
    start, end = today, today + dt.timedelta(days=7)
    agenda = client.get(API, params={"start": start.isoformat(), "end": end.isoformat()}).json()
    texts = {t["text"]: t for t in agenda["todos"]}
    assert "Morgen" in texts and "Überfällig" in texts  # overdue open tasks are included
    assert texts["Morgen"]["listSlug"] == slug
    sources = {s["id"]: s for s in agenda["sources"]}
    assert sources["calendar"]["available"] and sources["tasks"]["available"] and sources["home"]["readonly"]
    assert all(e["readonly"] for e in agenda["events"] if e["source"] == "home")
    assert agenda["timezone"] == "Europe/Zurich"


def test_agenda_and_input_validation(app_client: tuple[TestClient, AppContext]) -> None:
    client, _ctx = app_client
    assert client.get(API, params={"start": "2027-01-10", "end": "2027-01-01"}).status_code == 400
    assert client.get(API, params={"start": "2027-01-01", "end": "2028-03-01"}).status_code == 400
    bad = {"title": "X", "start": "2027-01-05T18:00:00", "end": "2027-01-05T19:00:00"}
    assert client.post(f"{API}/events", json=bad, headers=XHR).status_code == 400
    assert client.get(f"{API}/events/..%2Fsecret").status_code in (400, 404)
    assert client.get(f"{API}/events/zzzz9999").status_code == 404

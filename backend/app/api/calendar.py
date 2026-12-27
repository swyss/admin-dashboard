"""Calendar: own appointments, tasks with a due date and Home Assistant events."""

from __future__ import annotations

import asyncio
import datetime as dt
import logging
from typing import Annotated

from fastapi import APIRouter, Path, Query, Response
from starlette.concurrency import run_in_threadpool

from app.api.deps import author
from app.context import Ctx
from app.core.errors import AppError
from app.core.security import ControllerUser, CurrentUser
from app.models.calendar import Agenda, Appointment, CalendarSource, EventInput, Occurrence
from app.services.calendar import CalendarService, Window, check_window, due_todos, to_ics
from app.services.tasks import TasksService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/calendar", tags=["calendar"])
EventId = Annotated[str, Path(pattern=r"^[a-z0-9]{4,16}$")]
HOME_TIMEOUT_SECONDS = 8.0


def service(ctx: Ctx) -> CalendarService:
    return CalendarService(ctx.repos.get("calendar"), ctx.settings.home_timezone)


async def _home_events(ctx: Ctx, window: Window) -> tuple[list[Occurrence], str | None]:
    """Events of the home provider (Home Assistant or demo), read-only."""
    try:
        events = await asyncio.wait_for(ctx.home.provider.events(window.start, window.end, None), HOME_TIMEOUT_SECONDS)
    except Exception as exc:  # the calendar must work without Home Assistant
        logger.debug("Home events unavailable: %s", exc)
        return [], str(exc)[:200] or "unavailable"
    tz = window.start.tzinfo
    result = []
    for event in events:
        if event.all_day:
            start, end = event.start.astimezone(tz).date().isoformat(), event.end.astimezone(tz).date().isoformat()
            if end <= start:
                end = (dt.date.fromisoformat(start) + dt.timedelta(days=1)).isoformat()
        else:
            start, end = event.start.isoformat(), event.end.isoformat()
        result.append(
            Occurrence(
                id=f"home:{event.calendar_id}:{event.id}",
                event_id=event.id,
                source="home",
                title=event.title,
                all_day=event.all_day,
                start=start,
                end=end,
                location=event.location,
                description=event.description,
                readonly=True,
            )
        )
    return result, None


@router.get("", response_model=Agenda)
async def agenda(
    _user: CurrentUser,
    ctx: Ctx,
    start: Annotated[dt.date, Query()],
    end: Annotated[dt.date, Query()],
    home: Annotated[bool, Query()] = True,
) -> Agenda:
    """Everything between `start` (inclusive) and `end` (exclusive), local dates of the home time zone."""
    check_window(start, end)
    calendar = service(ctx)
    tz = calendar.tz
    window = Window(dt.datetime.combine(start, dt.time(), tz), dt.datetime.combine(end, dt.time(), tz))
    today = dt.datetime.now(tz).date()
    sources: list[CalendarSource] = []

    events: list[Occurrence] = []
    try:
        events = await run_in_threadpool(calendar.occurrences, window)
        sources.append(CalendarSource(id="calendar", name="Termine", color="primary", readonly=False, available=True))
    except AppError as exc:
        sources.append(
            CalendarSource(
                id="calendar", name="Termine", color="primary", readonly=True, available=False, message=exc.message
            )
        )

    todos = []
    try:
        todos = await run_in_threadpool(due_todos, TasksService(ctx.repos.get("tasks")), start, end, today)
        sources.append(CalendarSource(id="tasks", name="Aufgaben", color="warning", readonly=False, available=True))
    except AppError as exc:
        sources.append(
            CalendarSource(
                id="tasks", name="Aufgaben", color="warning", readonly=True, available=False, message=exc.message
            )
        )

    if home:
        home_events, problem = await _home_events(ctx, window)
        events += home_events
        sources.append(
            CalendarSource(
                id="home", name="Home", color="secondary", readonly=True, available=problem is None, message=problem
            )
        )
    events.sort(key=lambda e: (e.start[:10], not e.all_day, e.start))
    return Agenda(timezone=tz.key, start=start, end=end, events=events, todos=todos, sources=sources)


@router.get("/events/{event_id}", response_model=Appointment)
async def get_event(event_id: EventId, _user: CurrentUser, ctx: Ctx) -> Appointment:
    return await run_in_threadpool(service(ctx).get, event_id)


@router.post("/events", response_model=Appointment, status_code=201)
async def create_event(body: EventInput, user: ControllerUser, ctx: Ctx) -> Appointment:
    return await run_in_threadpool(service(ctx).create, body, author(user))


@router.put("/events/{event_id}", response_model=Appointment)
async def update_event(event_id: EventId, body: EventInput, user: ControllerUser, ctx: Ctx) -> Appointment:
    return await run_in_threadpool(service(ctx).update, event_id, body, author(user))


@router.delete("/events/{event_id}", status_code=204)
async def delete_event(
    event_id: EventId,
    user: ControllerUser,
    ctx: Ctx,
    occurrence: Annotated[dt.date | None, Query(description="Only this day of a series")] = None,
) -> Response:
    await run_in_threadpool(service(ctx).delete, event_id, author(user), occurrence)
    return Response(status_code=204)


@router.get("/export.ics", response_class=Response)
async def export_ics(_user: CurrentUser, ctx: Ctx) -> Response:
    """All own appointments as an iCalendar file (import into other calendar apps)."""
    calendar = service(ctx)
    events = await run_in_threadpool(calendar.events)
    return Response(
        to_ics(events, calendar.tz),
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="kalender.ics"', "Cache-Control": "no-store"},
    )

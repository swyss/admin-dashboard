"""Calendar: own appointments (git repository), tasks with a due date and Home Assistant events in one view.

Times: timed events carry an ISO datetime with offset; all-day events a date.
`end` is exclusive (like iCalendar): an all-day event on 24.12. ends on 25.12.
"""

from __future__ import annotations

import datetime as dt
import re
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from app.models.base import ApiModel
from app.models.repos import Priority

Frequency = Literal["daily", "weekly", "monthly", "yearly"]
Weekday = Literal["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
SourceId = Literal["calendar", "tasks", "home"]

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
COLOR = Annotated[str, StringConstraints(pattern=r"^(#[0-9a-fA-F]{6}|[a-z][a-z-]{1,20})$")]
MAX_DURATION_DAYS = 366


class Recurrence(ApiModel):
    freq: Frequency
    interval: int = Field(default=1, ge=1, le=99)
    until: dt.date | None = None
    count: int | None = Field(default=None, ge=1, le=999)
    weekdays: list[Weekday] | None = Field(default=None, max_length=7)

    @model_validator(mode="after")
    def _check(self) -> Recurrence:
        if self.until is not None and self.count is not None:
            raise ValueError("Use either until or count")
        if self.weekdays and self.freq != "weekly":
            raise ValueError("Weekdays only apply to weekly repetition")
        return self


def parse_moment(value: str, all_day: bool) -> dt.date | dt.datetime:
    """Date for all-day events, timezone-aware datetime otherwise."""
    if all_day:
        if not DATE_RE.fullmatch(value):
            raise ValueError("All-day events need dates (YYYY-MM-DD)")
        return dt.date.fromisoformat(value)
    try:
        moment = dt.datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("Invalid date/time") from exc
    if moment.tzinfo is None:
        raise ValueError("Date/time needs a UTC offset")
    return moment


class EventInput(ApiModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    all_day: bool = False
    start: Annotated[str, StringConstraints(max_length=40)]
    end: Annotated[str, StringConstraints(max_length=40)]
    location: Annotated[str | None, StringConstraints(max_length=200)] = None
    description: Annotated[str, StringConstraints(max_length=10_000)] = ""
    color: COLOR | None = None
    repeat: Recurrence | None = None
    exdates: list[dt.date] = Field(default_factory=list, max_length=500)

    def bounds(self) -> tuple[dt.date | dt.datetime, dt.date | dt.datetime]:
        return parse_moment(self.start, self.all_day), parse_moment(self.end, self.all_day)

    @model_validator(mode="after")
    def _check(self) -> EventInput:
        start, end = self.bounds()
        if isinstance(start, dt.datetime) and isinstance(end, dt.datetime):
            first_day = start.date()
            if end <= start:
                raise ValueError("The end must be after the start")
            days = (end - start).total_seconds() / 86400
        else:
            assert not isinstance(start, dt.datetime) and not isinstance(end, dt.datetime)
            first_day = start
            if end <= start:
                raise ValueError("The end must be after the start")
            days = (end - start).days
        if days > MAX_DURATION_DAYS:
            raise ValueError("Events can last at most one year")
        if self.repeat and self.repeat.until and self.repeat.until < first_day:
            raise ValueError("The repetition ends before the event starts")
        return self


class Appointment(EventInput):
    id: str
    path: str


class Occurrence(ApiModel):
    """One visible instance of an event (series are expanded)."""

    id: str
    event_id: str
    source: SourceId
    title: str
    all_day: bool
    start: str
    end: str
    color: str | None = None
    location: str | None = None
    description: str | None = None
    recurring: bool = False
    readonly: bool = False


class CalendarTodo(ApiModel):
    id: str
    list_slug: str
    list_title: str
    item_id: str
    text: str
    done: bool
    due: dt.date
    priority: Priority | None = None
    tags: list[str] = Field(default_factory=list)


class CalendarSource(ApiModel):
    id: SourceId
    name: str
    color: str
    readonly: bool
    available: bool
    message: str | None = None


class Agenda(ApiModel):
    timezone: str
    start: dt.date
    end: dt.date
    events: list[Occurrence]
    todos: list[CalendarTodo]
    sources: list[CalendarSource]

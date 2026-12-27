"""Appointments as Markdown files in the dedicated `calendar` git repository.

File `events/<year>/<date>-<slug>-<id>.md`:

    ---
    id: 3f2a9c1b
    title: Zahnarzt
    start: 2026-12-29T09:30:00+01:00     # all-day: 2026-12-24
    end: 2026-12-29T10:15:00+01:00       # all-day: last day, inclusive (24.12. = one day)
    location: Praxis am See
    color: info
    repeat: {freq: weekly, interval: 1, weekdays: [MO, WE], until: 2027-06-30}
    exdates: [2027-01-04]
    ---
    Free text (description)

The API uses an exclusive end for all-day events (iCalendar convention); in the
files the last day is written inclusively, which is easier to edit by hand.
Series are expanded with dateutil.rrule on local wall time, so a weekly 09:00
appointment stays at 09:00 across daylight saving time changes.
"""

from __future__ import annotations

import datetime as dt
import logging
from dataclasses import dataclass
from typing import Any, Literal
from zoneinfo import ZoneInfo

from dateutil import rrule

from app.core.errors import AppError, not_found
from app.models.calendar import Appointment, CalendarTodo, EventInput, Occurrence, Recurrence
from app.services.gitrepo.git import Author, GitRepository, InvalidPathError
from app.services.gitrepo.markdown import join_front_matter, new_id, slugify, split_front_matter
from app.services.tasks import TasksService

logger = logging.getLogger(__name__)

ROOT = "events"
MAX_OCCURRENCES = 2000
MAX_RANGE_DAYS = 400
FREQ: dict[str, Literal[0, 1, 2, 3, 4, 5, 6]] = {
    "daily": rrule.DAILY,
    "weekly": rrule.WEEKLY,
    "monthly": rrule.MONTHLY,
    "yearly": rrule.YEARLY,
}
WEEKDAYS = {
    "MO": rrule.MO,
    "TU": rrule.TU,
    "WE": rrule.WE,
    "TH": rrule.TH,
    "FR": rrule.FR,
    "SA": rrule.SA,
    "SU": rrule.SU,
}


# -----------------------------------------------------------------------------
# File format
# -----------------------------------------------------------------------------
def to_file(event_id: str, data: EventInput) -> str:
    start, end = data.bounds()
    meta: dict[str, Any] = {"id": event_id, "title": data.title}
    if data.all_day:
        assert isinstance(end, dt.date)
        meta["start"] = start.isoformat()
        meta["end"] = (end - dt.timedelta(days=1)).isoformat()  # inclusive in the file
        meta["all_day"] = True
    else:
        meta["start"] = start.isoformat()
        meta["end"] = end.isoformat()
    if data.location:
        meta["location"] = data.location
    if data.color:
        meta["color"] = data.color
    if data.repeat:
        meta["repeat"] = data.repeat.model_dump(exclude_none=True, mode="json")
    if data.exdates:
        meta["exdates"] = sorted({d.isoformat() for d in data.exdates})
    return join_front_matter(meta, data.description.strip() + "\n" if data.description.strip() else "")


def from_file(path: str, text: str) -> Appointment:
    meta, body = split_front_matter(text)
    all_day = bool(meta.get("all_day")) or (
        isinstance(meta.get("start"), dt.date) and not isinstance(meta.get("start"), dt.datetime)
    )

    def moment(value: Any) -> str:
        if isinstance(value, dt.datetime):
            return value.isoformat()
        if isinstance(value, dt.date):
            return value.isoformat()
        return str(value)

    start, end = moment(meta.get("start")), moment(meta.get("end") or meta.get("start"))
    if all_day:
        end = (dt.date.fromisoformat(end[:10]) + dt.timedelta(days=1)).isoformat()
        start = start[:10]
    repeat = meta.get("repeat")
    return Appointment(
        id=str(meta.get("id") or path.rsplit("-", 1)[-1].removesuffix(".md")),
        path=path,
        title=str(meta.get("title") or path.rsplit("/", 1)[-1].removesuffix(".md")),
        all_day=all_day,
        start=start,
        end=end,
        location=meta.get("location"),
        color=meta.get("color"),
        description=body.strip(),
        repeat=Recurrence.model_validate(repeat) if isinstance(repeat, dict) else None,
        exdates=[dt.date.fromisoformat(str(d)[:10]) for d in meta.get("exdates") or []],
    )


def event_path(event_id: str, data: EventInput) -> str:
    start, _ = data.bounds()
    day = start.date() if isinstance(start, dt.datetime) else start
    return f"{ROOT}/{day.year}/{day.isoformat()}-{slugify(data.title)[:50] or 'termin'}-{event_id}.md"


# -----------------------------------------------------------------------------
# Series expansion
# -----------------------------------------------------------------------------
@dataclass(frozen=True)
class Window:
    start: dt.datetime  # aware, inclusive
    end: dt.datetime  # aware, exclusive


def expand(event: Appointment, window: Window, tz: ZoneInfo) -> list[tuple[str, str]]:
    """(start, end) of every occurrence overlapping the window, in the event's format."""
    start, end = event.bounds()
    exdates = set(event.exdates)
    result: list[tuple[str, str]] = []

    if event.all_day:
        assert not isinstance(start, dt.datetime) and not isinstance(end, dt.datetime)
        length = end - start
        first = dt.datetime.combine(start, dt.time())
        window_start = window.start.astimezone(tz).replace(tzinfo=None)
        window_end = window.end.astimezone(tz).replace(tzinfo=None)
        for occurrence in _starts(event.repeat, first, window_start - length, window_end):
            day = occurrence.date()
            if day in exdates:
                continue
            if occurrence < window_end and occurrence + length > window_start:
                result.append((day.isoformat(), (day + length).isoformat()))
        return result

    assert isinstance(start, dt.datetime) and isinstance(end, dt.datetime)
    duration = end - start
    local = start.astimezone(tz).replace(tzinfo=None)  # wall time keeps across DST
    for occurrence in _starts(
        event.repeat,
        local,
        window.start.astimezone(tz).replace(tzinfo=None) - duration,
        window.end.astimezone(tz).replace(tzinfo=None),
    ):
        if occurrence.date() in exdates:
            continue
        aware = occurrence.replace(tzinfo=tz)
        if aware < window.end and aware + duration > window.start:
            result.append((aware.isoformat(), (aware + duration).isoformat()))
    return result


def _starts(
    repeat: Recurrence | None, first: dt.datetime, after: dt.datetime, before: dt.datetime
) -> list[dt.datetime]:
    if repeat is None:
        return [first]  # the caller checks the overlap with the window
    rule = rrule.rrule(
        FREQ[repeat.freq],
        dtstart=first,
        interval=repeat.interval,
        count=repeat.count,
        until=dt.datetime.combine(repeat.until, dt.time.max) if repeat.until else None,
        byweekday=[WEEKDAYS[d] for d in repeat.weekdays] if repeat.weekdays else None,
    )
    starts: list[dt.datetime] = []
    for occurrence in rule.xafter(after, inc=True):
        if occurrence >= before or len(starts) >= MAX_OCCURRENCES:
            break
        starts.append(occurrence)
    return starts


# -----------------------------------------------------------------------------
# Service
# -----------------------------------------------------------------------------
class CalendarService:
    def __init__(self, repo: GitRepository, timezone: str) -> None:
        self.repo = repo
        self.tz = ZoneInfo(timezone)

    def _paths(self) -> list[str]:
        return [p for p in self.repo.list_files() if p.startswith(f"{ROOT}/")]

    def events(self) -> list[Appointment]:
        result = []
        for path in self._paths():
            try:
                result.append(from_file(path, self.repo.read(path)))
            except (ValueError, TypeError, InvalidPathError) as exc:
                logger.warning("Skipping invalid calendar file %s: %s", path, exc)
        return result

    def get(self, event_id: str) -> Appointment:
        suffix = f"-{event_id}.md"
        for path in self._paths():
            if path.endswith(suffix):
                return from_file(path, self.repo.read(path))
        raise not_found("Event")

    def create(self, data: EventInput, author: Author) -> Appointment:
        event_id = new_id()
        path = event_path(event_id, data)
        self.repo.write(path, to_file(event_id, data), author, f"Termin: {data.title}")
        return from_file(path, self.repo.read(path))

    def update(self, event_id: str, data: EventInput, author: Author) -> Appointment:
        with self.repo.lock:
            current = self.get(event_id)
            path = event_path(event_id, data)
            if path != current.path:
                self.repo.move(current.path, path, author, f"Termin verschoben: {data.title}")
            self.repo.write(path, to_file(event_id, data), author, f"Termin: {data.title}")
            return from_file(path, self.repo.read(path))

    def delete(self, event_id: str, author: Author, occurrence: dt.date | None = None) -> None:
        """Deletes the event, or for a series only the occurrence on that (local) day."""
        with self.repo.lock:
            current = self.get(event_id)
            if occurrence is not None and current.repeat is not None:
                data = EventInput.model_validate(
                    current.model_dump(exclude={"id", "path", "exdates"}) | {"exdates": [*current.exdates, occurrence]}
                )
                self.repo.write(current.path, to_file(event_id, data), author, f"Termin ausgelassen: {occurrence}")
                return
            self.repo.delete(current.path, author, f"Termin gelöscht: {current.title}")

    def occurrences(self, window: Window) -> list[Occurrence]:
        result: list[Occurrence] = []
        for event in self.events():
            for start, end in expand(event, window, self.tz):
                result.append(
                    Occurrence(
                        id=f"{event.id}@{start}" if event.repeat else event.id,
                        event_id=event.id,
                        source="calendar",
                        title=event.title,
                        all_day=event.all_day,
                        start=start,
                        end=end,
                        color=event.color,
                        location=event.location,
                        description=event.description or None,
                        recurring=event.repeat is not None,
                    )
                )
                if len(result) >= MAX_OCCURRENCES:
                    return result
        return result

    def seed_demo(self) -> bool:
        if self._paths():
            return False
        system = Author("modular-admin", "system")
        today = dt.datetime.now(self.tz).date()

        def at(days: int, hour: int, minute: int = 0) -> str:
            return dt.datetime.combine(today + dt.timedelta(days=days), dt.time(hour, minute), self.tz).isoformat()

        samples = [
            EventInput(title="Zahnarzt", start=at(2, 9, 30), end=at(2, 10, 15), location="Praxis am See", color="info"),
            EventInput(
                title="Teammeeting",
                start=at(0, 10),
                end=at(0, 11),
                color="primary",
                repeat=Recurrence(freq="weekly", weekdays=["MO", "WE"]),
            ),
            EventInput(title="Mittagessen mit Anna", start=at(1, 12), end=at(1, 13, 30), location="Rheinbad"),
            EventInput(
                title="Joggen",
                start=at(0, 18, 30),
                end=at(0, 19, 30),
                color="success",
                repeat=Recurrence(freq="weekly", interval=1, weekdays=["TU", "TH", "SA"]),
            ),
            EventInput(
                title="Skiferien",
                all_day=True,
                start=(today + dt.timedelta(days=9)).isoformat(),
                end=(today + dt.timedelta(days=14)).isoformat(),
                location="Arosa",
                color="warning",
            ),
            EventInput(
                title="Abfall Papier",
                all_day=True,
                start=(today + dt.timedelta(days=4)).isoformat(),
                end=(today + dt.timedelta(days=5)).isoformat(),
                color="secondary",
                repeat=Recurrence(freq="monthly", count=12),
            ),
        ]
        for sample in samples:
            self.create(sample, system)
        return True


# -----------------------------------------------------------------------------
# Tasks with a due date
# -----------------------------------------------------------------------------
def due_todos(tasks: TasksService, start: dt.date, end: dt.date, today: dt.date) -> list[CalendarTodo]:
    """Tasks due in [start, end); open tasks that are overdue appear as well (on their due day)."""
    result = []
    for task_list in tasks.all():
        for item in task_list.items:
            if item.due is None:
                continue
            in_range = start <= item.due < end
            overdue = not item.done and item.due < today
            if in_range or overdue:
                result.append(
                    CalendarTodo(
                        id=f"{task_list.slug}:{item.id}",
                        list_slug=task_list.slug,
                        list_title=task_list.title,
                        item_id=item.id,
                        text=item.text,
                        done=item.done,
                        due=item.due,
                        priority=item.priority,
                        tags=item.tags,
                    )
                )
    return sorted(result, key=lambda t: (t.due, t.done, t.text.lower()))


def check_window(start: dt.date, end: dt.date) -> None:
    if end <= start:
        raise AppError(400, "VALIDATION_ERROR", "end must be after start")
    if (end - start).days > MAX_RANGE_DAYS:
        raise AppError(400, "VALIDATION_ERROR", f"At most {MAX_RANGE_DAYS} days at once")


# -----------------------------------------------------------------------------
# iCalendar export (RFC 5545)
# -----------------------------------------------------------------------------
def _escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r\n", "\\n").replace("\n", "\\n")
    )


def _fold(line: str) -> list[str]:
    """Lines longer than 75 octets are folded (continuation lines start with a space)."""
    data = line.encode()
    if len(data) <= 75:
        return [line]
    parts: list[str] = []
    current = b""
    for char in line:
        encoded = char.encode()
        if len(current) + len(encoded) > (75 if not parts else 74):
            parts.append(current.decode())
            current = b""
        current += encoded
    parts.append(current.decode())
    return [parts[0]] + [" " + p for p in parts[1:]]


def to_ics(events: list[Appointment], tz: ZoneInfo, now: dt.datetime | None = None) -> str:
    stamp = (now or dt.datetime.now(dt.UTC)).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//modular-admin//calendar//DE",
        "CALSCALE:GREGORIAN",
        f"X-WR-TIMEZONE:{tz.key}",
    ]
    for event in events:
        start, end = event.bounds()
        lines += ["BEGIN:VEVENT", f"UID:{event.id}@modular-admin", f"DTSTAMP:{stamp}"]
        if event.all_day:
            lines.append(f"DTSTART;VALUE=DATE:{start.strftime('%Y%m%d')}")
            lines.append(f"DTEND;VALUE=DATE:{end.strftime('%Y%m%d')}")
        else:
            assert isinstance(start, dt.datetime) and isinstance(end, dt.datetime)
            lines.append(f"DTSTART;TZID={tz.key}:{start.astimezone(tz).strftime('%Y%m%dT%H%M%S')}")
            lines.append(f"DTEND;TZID={tz.key}:{end.astimezone(tz).strftime('%Y%m%dT%H%M%S')}")
        lines.append(f"SUMMARY:{_escape(event.title)}")
        if event.location:
            lines.append(f"LOCATION:{_escape(event.location)}")
        if event.description:
            lines.append(f"DESCRIPTION:{_escape(event.description)}")
        if event.repeat:
            rule = [f"FREQ={event.repeat.freq.upper()}", f"INTERVAL={event.repeat.interval}"]
            if event.repeat.count:
                rule.append(f"COUNT={event.repeat.count}")
            if event.repeat.until:
                rule.append(f"UNTIL={event.repeat.until.strftime('%Y%m%d')}T235959Z")
            if event.repeat.weekdays:
                rule.append("BYDAY=" + ",".join(event.repeat.weekdays))
            lines.append("RRULE:" + ";".join(rule))
            for day in sorted(event.exdates):
                if event.all_day:
                    lines.append(f"EXDATE;VALUE=DATE:{day.strftime('%Y%m%d')}")
                else:
                    assert isinstance(start, dt.datetime)
                    wall = start.astimezone(tz).strftime("%H%M%S")
                    lines.append(f"EXDATE;TZID={tz.key}:{day.strftime('%Y%m%d')}T{wall}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(folded for line in lines for folded in _fold(line)) + "\r\n"

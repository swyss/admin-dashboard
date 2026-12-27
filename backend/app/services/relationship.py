"""Relationship data in PostgreSQL (one shared space per installation)."""

from __future__ import annotations

import calendar
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import Row, Table, delete, func, insert, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.core.errors import AppError, not_found
from app.models.relationship import (
    Balance,
    DateBase,
    Expense,
    ExpenseBase,
    Idea,
    IdeaBase,
    IdeaUpdate,
    ImportantDate,
    MoodCheckIn,
    MoodEntry,
    Note,
    NoteBase,
    NoteUpdate,
    Profile,
    RelationshipOverview,
    TogetherStats,
)
from app.services.db import Database, rel_dates, rel_expenses, rel_ideas, rel_moods, rel_notes, rel_profile

MOOD_DAYS = 30
CENT = Decimal("0.01")


def _shift_year(day: date, year: int) -> date:
    # 29 February falls back to 28 February in non-leap years
    if day.month == 2 and day.day == 29 and not calendar.isleap(year):
        return date(year, 2, 28)
    return day.replace(year=year)


def next_occurrence(day: date, today: date, yearly: bool) -> date:
    if not yearly:
        return day
    candidate = _shift_year(day, today.year)
    return candidate if candidate >= today else _shift_year(day, today.year + 1)


def together_stats(since: date, today: date) -> TogetherStats:
    days = (today - since).days
    years = today.year - since.year - ((today.month, today.day) < (since.month, since.day))
    anchor = _shift_year(since, since.year + years)
    months = (today.year - anchor.year) * 12 + today.month - anchor.month - (today.day < anchor.day)
    month_anchor_year = anchor.year + (anchor.month - 1 + months) // 12
    month_anchor_month = (anchor.month - 1 + months) % 12 + 1
    last_day = calendar.monthrange(month_anchor_year, month_anchor_month)[1]
    month_anchor = date(month_anchor_year, month_anchor_month, min(since.day, last_day))
    anniversary = next_occurrence(since, today, True)
    milestone = (days // 1000 + 1) * 1000
    return TogetherStats(
        days=days,
        years=years,
        months=months,
        remaining_days=(today - month_anchor).days,
        next_anniversary=anniversary,
        days_to_anniversary=(anniversary - today).days,
        next_milestone_days=milestone,
        next_milestone_date=since + timedelta(days=milestone),
    )


def balance(expenses: list[Expense]) -> Balance:
    paid = {"a": Decimal(0), "b": Decimal(0)}
    owed = {"a": Decimal(0), "b": Decimal(0)}
    open_count = 0
    for e in expenses:
        if e.settled:
            continue
        open_count += 1
        amount = Decimal(str(e.amount))
        share_a = (amount * e.share_a / 100).quantize(CENT, ROUND_HALF_UP)
        paid[e.paid_by] += amount
        owed["a"] += share_a
        owed["b"] += amount - share_a
    # What A paid beyond A's own share is owed by B
    diff = paid["a"] - owed["a"]
    return Balance(
        total=float(paid["a"] + paid["b"]),
        paid_a=float(paid["a"]),
        paid_b=float(paid["b"]),
        owed_a=float(owed["a"]),
        owed_b=float(owed["b"]),
        balance=float(diff),
        open_count=open_count,
    )


class RelationshipService:
    def __init__(self, db: Database, timezone: str, *, clock: Callable[[], float] | None = None) -> None:
        self._db = db
        self._tz = ZoneInfo(timezone)
        self._clock = clock

    def today(self) -> date:
        now = datetime.fromtimestamp(self._clock(), UTC) if self._clock else datetime.now(UTC)
        return now.astimezone(self._tz).date()

    # -- Overview -----------------------------------------------------------------
    def overview(self) -> RelationshipOverview:
        profile = self.profile()
        expenses = self.expenses()
        return RelationshipOverview(
            profile=profile,
            stats=together_stats(profile.together_since, self.today()) if profile else None,
            dates=self.dates(),
            notes=self.notes(),
            ideas=self.ideas(),
            expenses=expenses,
            balance=balance(expenses),
            moods=self.moods(),
        )

    # -- Profile ------------------------------------------------------------------
    def profile(self) -> Profile | None:
        with self._db.begin() as conn:
            row = conn.execute(select(rel_profile).where(rel_profile.c.id == 1)).first()
        if row is None:
            return None
        return Profile.model_construct(
            partner_a=row.partner_a, partner_b=row.partner_b, together_since=row.together_since, currency=row.currency
        )

    def save_profile(self, data: Profile) -> Profile:
        values = data.model_dump()
        stmt = pg_insert(rel_profile).values(id=1, **values)
        with self._db.begin() as conn:
            conn.execute(stmt.on_conflict_do_update(index_elements=[rel_profile.c.id], set_=values))
        return data

    # -- Dates --------------------------------------------------------------------
    def dates(self) -> list[ImportantDate]:
        today = self.today()
        with self._db.begin() as conn:
            rows = conn.execute(select(rel_dates)).all()
        items = [self._date(r, today) for r in rows]
        # Past one-off dates go to the end
        return sorted(items, key=lambda d: (d.days_until < 0, abs(d.days_until)))

    def create_date(self, data: DateBase) -> ImportantDate:
        with self._db.begin() as conn:
            new_id = conn.execute(insert(rel_dates).values(**data.model_dump()).returning(rel_dates.c.id)).scalar_one()
            row = conn.execute(select(rel_dates).where(rel_dates.c.id == new_id)).one()
        return self._date(row, self.today())

    def update_date(self, item_id: int, data: DateBase) -> ImportantDate:
        self._update(rel_dates, item_id, data.model_dump(), "Date")
        with self._db.begin() as conn:
            row = conn.execute(select(rel_dates).where(rel_dates.c.id == item_id)).one()
        return self._date(row, self.today())

    def delete_date(self, item_id: int) -> None:
        self._delete(rel_dates, item_id, "Date")

    def _date(self, row: Row[Any], today: date) -> ImportantDate:
        nxt = next_occurrence(row.date, today, row.yearly)
        years = nxt.year - row.date.year if row.yearly and row.kind in ("anniversary", "birthday") else None
        return ImportantDate(
            id=row.id,
            title=row.title,
            date=row.date,
            kind=row.kind,
            yearly=row.yearly,
            notes=row.notes,
            next_date=nxt,
            days_until=(nxt - today).days,
            years=years,
        )

    # -- Notes --------------------------------------------------------------------
    def notes(self) -> list[Note]:
        with self._db.begin() as conn:
            rows = conn.execute(
                select(rel_notes).order_by(rel_notes.c.pinned.desc(), rel_notes.c.created_at.desc())
            ).all()
        return [
            Note(id=r.id, author=r.author, text=r.text, color=r.color, pinned=r.pinned, created_at=r.created_at)
            for r in rows
        ]

    def create_note(self, data: NoteBase, author: str) -> Note:
        with self._db.begin() as conn:
            row = conn.execute(
                insert(rel_notes).values(author=author, **data.model_dump()).returning(*rel_notes.c)
            ).one()
        return Note(
            id=row.id, author=row.author, text=row.text, color=row.color, pinned=row.pinned, created_at=row.created_at
        )

    def update_note(self, item_id: int, data: NoteUpdate) -> Note:
        self._update(rel_notes, item_id, data.model_dump(exclude_none=True), "Note")
        return next(n for n in self.notes() if n.id == item_id)

    def delete_note(self, item_id: int) -> None:
        self._delete(rel_notes, item_id, "Note")

    # -- Ideas --------------------------------------------------------------------
    def ideas(self) -> list[Idea]:
        with self._db.begin() as conn:
            rows = conn.execute(select(rel_ideas).order_by(rel_ideas.c.done, rel_ideas.c.id.desc())).all()
        return [
            Idea(
                id=r.id,
                title=r.title,
                category=r.category,
                cost=r.cost,
                done=r.done,
                done_at=r.done_at,
                created_by=r.created_by,
            )
            for r in rows
        ]

    def create_idea(self, data: IdeaBase, author: str) -> Idea:
        with self._db.begin() as conn:
            new_id = conn.execute(
                insert(rel_ideas).values(created_by=author, **data.model_dump()).returning(rel_ideas.c.id)
            ).scalar_one()
        return next(i for i in self.ideas() if i.id == new_id)

    def update_idea(self, item_id: int, data: IdeaUpdate) -> Idea:
        values = data.model_dump(exclude_none=True)
        if "done" in values:
            values["done_at"] = self.today() if values["done"] else None
        self._update(rel_ideas, item_id, values, "Idea")
        return next(i for i in self.ideas() if i.id == item_id)

    def delete_idea(self, item_id: int) -> None:
        self._delete(rel_ideas, item_id, "Idea")

    # -- Expenses -----------------------------------------------------------------
    def expenses(self, limit: int = 200) -> list[Expense]:
        with self._db.begin() as conn:
            rows = conn.execute(
                select(rel_expenses).order_by(rel_expenses.c.date.desc(), rel_expenses.c.id.desc()).limit(limit)
            ).all()
        return [
            Expense(
                id=r.id,
                title=r.title,
                amount=float(r.amount),
                paid_by=r.paid_by,
                share_a=r.share_a,
                date=r.date,
                category=r.category,
                settled=r.settled,
            )
            for r in rows
        ]

    def create_expense(self, data: ExpenseBase) -> Expense:
        values = data.model_dump()
        values["amount"] = Decimal(str(values["amount"])).quantize(CENT)
        with self._db.begin() as conn:
            new_id = conn.execute(insert(rel_expenses).values(**values).returning(rel_expenses.c.id)).scalar_one()
        return next(e for e in self.expenses() if e.id == new_id)

    def delete_expense(self, item_id: int) -> None:
        self._delete(rel_expenses, item_id, "Expense")

    def settle_all(self) -> int:
        with self._db.begin() as conn:
            result = conn.execute(update(rel_expenses).where(rel_expenses.c.settled.is_(False)).values(settled=True))
        return int(result.rowcount or 0)

    # -- Moods --------------------------------------------------------------------
    def moods(self) -> list[MoodEntry]:
        since = self.today() - timedelta(days=MOOD_DAYS - 1)
        with self._db.begin() as conn:
            rows = conn.execute(select(rel_moods).where(rel_moods.c.date >= since).order_by(rel_moods.c.date)).all()
        return [MoodEntry(partner=r.partner, date=r.date, mood=r.mood, note=r.note) for r in rows]

    def check_in(self, data: MoodCheckIn) -> MoodEntry:
        day = data.date or self.today()
        if day > self.today() or day < self.today() - timedelta(days=MOOD_DAYS):
            raise AppError(400, "VALIDATION_ERROR", f"date must be within the last {MOOD_DAYS} days")
        values = {"partner": data.partner, "date": day, "mood": data.mood, "note": data.note}
        stmt = pg_insert(rel_moods).values(**values)
        with self._db.begin() as conn:
            conn.execute(
                stmt.on_conflict_do_update(
                    constraint="ux_rel_moods_partner_date", set_={"mood": data.mood, "note": data.note}
                )
            )
        return MoodEntry(**values)

    # -- Generic ------------------------------------------------------------------
    def _delete(self, table: Table, item_id: int, what: str) -> None:
        with self._db.begin() as conn:
            if conn.execute(delete(table).where(table.c.id == item_id)).rowcount == 0:
                raise not_found(what)

    def _update(self, table: Table, item_id: int, values: dict[str, Any], what: str) -> None:
        with self._db.begin() as conn:
            if not values:
                if conn.execute(select(func.count()).where(table.c.id == item_id)).scalar_one() == 0:
                    raise not_found(what)
                return
            if conn.execute(update(table).where(table.c.id == item_id).values(**values)).rowcount == 0:
                raise not_found(what)

    # -- Demo data ----------------------------------------------------------------
    def seed_demo(self) -> bool:
        if self.profile() is not None:
            return False
        today = self.today()
        since = _shift_year(today - timedelta(days=60), today.year - 6)
        self.save_profile(Profile(partner_a="Alex", partner_b="Sam", together_since=since))
        for data in (
            DateBase(title="Jahrestag", date=since, kind="anniversary"),
            DateBase(title="Geburtstag Alex", date=_shift_year(today + timedelta(days=24), 1992), kind="birthday"),
            DateBase(title="Geburtstag Sam", date=_shift_year(today + timedelta(days=143), 1994), kind="birthday"),
            DateBase(title="Wochenende Engadin", date=today + timedelta(days=11), kind="trip", yearly=False),
            DateBase(title="Konzert Hallenstadion", date=today + timedelta(days=37), kind="event", yearly=False),
        ):
            self.create_date(data)
        self.create_note(
            NoteBase(text="Pflanzen giessen nicht vergessen, ich bin bis Freitag weg.", color="green", pinned=True),
            "Alex",
        )
        self.create_note(NoteBase(text="Reservation Samstag 19:30 bestätigt.", color="blue"), "Sam")
        self.create_note(NoteBase(text="Einkauf: Milch, Brot, Basilikum, Kaffee", color="yellow"), "Sam")
        for idea in (
            IdeaBase(title="Kochkurs Thai", category="experience", cost=2),
            IdeaBase(title="Sonnenaufgang auf dem Uetliberg", category="date", cost=0),
            IdeaBase(title="Interrail durch Skandinavien", category="trip", cost=3),
            IdeaBase(title="Balkon bepflanzen", category="home", cost=1),
            IdeaBase(title="Fondue-Abend mit Freunden", category="food", cost=1),
        ):
            self.create_idea(idea, "Alex")
        done = self.ideas()[-1]
        self.update_idea(done.id, IdeaUpdate(done=True))
        for title, amount, by, share, ago, cat in (
            ("Wocheneinkauf", 142.35, "a", 50, 1, "groceries"),
            ("Pizza", 48.0, "b", 50, 3, "dining"),
            ("Bahnbillette Engadin", 196.0, "a", 50, 5, "travel"),
            ("Putzmittel", 23.9, "b", 50, 6, "home"),
            ("Kino", 38.0, "b", 50, 9, "leisure"),
            ("Geschenk Mama Sam", 85.0, "a", 0, 12, "gifts"),
        ):
            self.create_expense(
                ExpenseBase(
                    title=title,
                    amount=amount,
                    paid_by=by,
                    share_a=share,
                    date=today - timedelta(days=ago),
                    category=cat,
                )
            )
        pattern_a = [4, 4, 3, 5, 4, 2, 3, 4, 5, 4, 4, 3, 4, 5]
        pattern_b = [3, 4, 4, 4, 5, 3, 3, 4, 4, 5, 3, 4, 4, 4]
        for i in range(14):
            day = today - timedelta(days=13 - i)
            self.check_in(MoodCheckIn(partner="a", mood=pattern_a[i], date=day))
            if i != 13:
                self.check_in(MoodCheckIn(partner="b", mood=pattern_b[i], date=day))
        return True

"""Relationship dashboard: shared dates, notes, ideas, expenses and mood check-ins."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import Field, field_validator

from .base import ApiModel

Partner = Literal["a", "b"]
DateKind = Literal["anniversary", "birthday", "trip", "event", "other"]
NoteColor = Literal["yellow", "blue", "green", "pink", "grey"]
IdeaCategory = Literal["date", "trip", "experience", "home", "food"]
ExpenseCategory = Literal["groceries", "home", "dining", "travel", "leisure", "gifts", "other"]


class Profile(ApiModel):
    partner_a: str = Field(min_length=1, max_length=60)
    partner_b: str = Field(min_length=1, max_length=60)
    together_since: dt.date
    currency: str = Field(default="CHF", pattern=r"^[A-Z]{3}$")

    @field_validator("together_since")
    @classmethod
    def _not_future(cls, value: dt.date) -> dt.date:
        if value > dt.date.today():
            raise ValueError("must not be in the future")
        return value


class TogetherStats(ApiModel):
    days: int
    years: int
    months: int
    remaining_days: int
    next_anniversary: dt.date
    days_to_anniversary: int
    next_milestone_days: int  # next multiple of 1000 days
    next_milestone_date: dt.date


# -----------------------------------------------------------------------------
# Dates
# -----------------------------------------------------------------------------
class DateBase(ApiModel):
    title: str = Field(min_length=1, max_length=80)
    date: dt.date
    kind: DateKind = "event"
    yearly: bool = True
    notes: str = Field(default="", max_length=500)


class ImportantDate(DateBase):
    id: int
    next_date: dt.date
    days_until: int
    years: int | None  # completed years at the next occurrence (anniversaries, birthdays)


# -----------------------------------------------------------------------------
# Notes
# -----------------------------------------------------------------------------
class NoteBase(ApiModel):
    text: str = Field(min_length=1, max_length=1000)
    color: NoteColor = "yellow"
    pinned: bool = False


class NoteUpdate(ApiModel):
    text: str | None = Field(default=None, min_length=1, max_length=1000)
    color: NoteColor | None = None
    pinned: bool | None = None


class Note(NoteBase):
    id: int
    author: str
    created_at: dt.datetime


# -----------------------------------------------------------------------------
# Ideas / bucket list
# -----------------------------------------------------------------------------
class IdeaBase(ApiModel):
    title: str = Field(min_length=1, max_length=120)
    category: IdeaCategory = "date"
    cost: int = Field(default=1, ge=0, le=3)


class IdeaUpdate(ApiModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    category: IdeaCategory | None = None
    cost: int | None = Field(default=None, ge=0, le=3)
    done: bool | None = None


class Idea(IdeaBase):
    id: int
    done: bool
    done_at: dt.date | None
    created_by: str


# -----------------------------------------------------------------------------
# Shared expenses
# -----------------------------------------------------------------------------
class ExpenseBase(ApiModel):
    title: str = Field(min_length=1, max_length=120)
    amount: float = Field(gt=0, le=1_000_000)
    paid_by: Partner
    share_a: int = Field(default=50, ge=0, le=100)  # share of partner A in percent
    date: dt.date
    category: ExpenseCategory = "other"

    @field_validator("amount")
    @classmethod
    def _cents(cls, value: float) -> float:
        return round(value, 2)


class Expense(ExpenseBase):
    id: int
    settled: bool


class Balance(ApiModel):
    total: float
    paid_a: float
    paid_b: float
    owed_a: float  # A's share of all open expenses
    owed_b: float
    balance: float  # > 0: B owes A, < 0: A owes B
    open_count: int


# -----------------------------------------------------------------------------
# Mood check-in
# -----------------------------------------------------------------------------
class MoodCheckIn(ApiModel):
    partner: Partner
    mood: int = Field(ge=1, le=5)
    note: str = Field(default="", max_length=200)
    date: dt.date | None = None  # default: today


class MoodEntry(ApiModel):
    partner: Partner
    date: dt.date
    mood: int
    note: str


class RelationshipOverview(ApiModel):
    profile: Profile | None
    stats: TogetherStats | None
    dates: list[ImportantDate]
    notes: list[Note]
    ideas: list[Idea]
    expenses: list[Expense]
    balance: Balance
    moods: list[MoodEntry]

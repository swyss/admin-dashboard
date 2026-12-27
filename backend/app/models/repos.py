"""Git-backed apps: repository status, notes, task lists and the ledger."""

from __future__ import annotations

import datetime as dt
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import Field, field_validator

from .base import ApiModel

RepoState = Literal["local", "synced", "ahead", "behind", "conflict", "error", "unavailable"]
PathStr = str  # validated by the git layer (relative, no traversal, .md)
TAG = r"^[\w-]{1,40}$"


class RepoStatus(ApiModel):
    key: str
    title: str
    remote: str
    branch: str
    head: str | None
    ahead: int
    behind: int
    state: RepoState
    last_sync_at: dt.datetime | None
    last_error: str | None
    files: int


class Commit(ApiModel):
    sha: str
    author: str
    date: dt.datetime
    message: str


class ConflictResolution(ApiModel):
    backup_branch: str


# -----------------------------------------------------------------------------
# Notes
# -----------------------------------------------------------------------------
def _tags(value: list[str]) -> list[str]:
    import re

    clean: list[str] = []
    for tag in value:
        tag = tag.strip().lstrip("#")
        if not re.match(TAG, tag):
            raise ValueError(f"invalid tag {tag!r}")
        if tag.lower() not in (t.lower() for t in clean):
            clean.append(tag)
    return clean[:20]


class NoteMeta(ApiModel):
    path: str
    folder: str
    title: str
    tags: list[str]
    pinned: bool
    created: dt.datetime | None
    updated: dt.datetime | None
    size: int
    excerpt: str


class NoteFile(NoteMeta):
    content: str
    sha: str


class NoteCreate(ApiModel):
    folder: str = Field(default="", max_length=200)
    title: str = Field(min_length=1, max_length=120)
    content: str = Field(default="", max_length=500_000)
    tags: list[str] = Field(default_factory=list)

    _t = field_validator("tags")(_tags)


class NoteSave(ApiModel):
    path: PathStr = Field(min_length=4, max_length=255)
    title: str = Field(min_length=1, max_length=120)
    content: str = Field(max_length=500_000)
    tags: list[str] = Field(default_factory=list)
    pinned: bool = False
    # Blob id the editor started from; a different current id means someone else changed the note
    base_sha: str = Field(pattern=r"^[0-9a-f]{40}$")

    _t = field_validator("tags")(_tags)


class NoteMove(ApiModel):
    source: PathStr = Field(min_length=4, max_length=255)
    destination: PathStr = Field(min_length=4, max_length=255)


class NoteVersion(ApiModel):
    sha: str
    content: str


# -----------------------------------------------------------------------------
# Tasks
# -----------------------------------------------------------------------------
Priority = Literal["high", "medium", "low"]


class TaskItem(ApiModel):
    id: str
    text: str
    done: bool
    priority: Priority | None = None
    due: dt.date | None = None
    tags: list[str] = Field(default_factory=list)


class TaskList(ApiModel):
    slug: str
    title: str
    description: str
    items: list[TaskItem]
    open: int
    done: int


class TaskListCreate(ApiModel):
    title: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=2000)


class TaskListUpdate(ApiModel):
    title: str | None = Field(default=None, min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=2000)


class TaskCreate(ApiModel):
    text: str = Field(min_length=1, max_length=300)
    priority: Priority | None = None
    due: dt.date | None = None
    tags: list[str] = Field(default_factory=list)

    _t = field_validator("tags")(_tags)

    @field_validator("text")
    @classmethod
    def _single_line(cls, value: str) -> str:
        return " ".join(value.split())


class TaskUpdate(ApiModel):
    text: str | None = Field(default=None, min_length=1, max_length=300)
    done: bool | None = None
    priority: Priority | Literal["none"] | None = None
    due: dt.date | Literal["none"] | None = None
    tags: list[str] | None = None

    @field_validator("tags")
    @classmethod
    def _check_tags(cls, value: list[str] | None) -> list[str] | None:
        return None if value is None else _tags(value)

    @field_validator("text")
    @classmethod
    def _single_line(cls, value: str | None) -> str | None:
        return None if value is None else " ".join(value.split())


class TaskReorder(ApiModel):
    ids: list[str] = Field(max_length=1000)


# -----------------------------------------------------------------------------
# Ledger
# -----------------------------------------------------------------------------
EntryKind = Literal["expense", "income"]
MONTH = r"^\d{4}-(0[1-9]|1[0-2])$"


class LedgerEntryInput(ApiModel):
    date: dt.date
    description: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=40)
    amount: float = Field(gt=0, le=10_000_000)
    kind: EntryKind = "expense"
    account: str = Field(default="", max_length=40)

    @field_validator("amount")
    @classmethod
    def _cents(cls, value: float) -> float:
        # Decimal from the shortest repr: 89.955 -> 89.96 (float round() would give 89.95)
        return float(Decimal(str(value)).quantize(Decimal("0.01"), ROUND_HALF_UP))

    @field_validator("description", "category", "account")
    @classmethod
    def _single_line(cls, value: str) -> str:
        return " ".join(value.split())


class LedgerEntry(LedgerEntryInput):
    id: str


class CategoryTotal(ApiModel):
    category: str
    amount: float
    share: float


class LedgerMonth(ApiModel):
    month: str
    currency: str
    entries: list[LedgerEntry]
    expenses: float
    income: float
    balance: float
    by_category: list[CategoryTotal]
    by_day: dict[str, float]  # YYYY-MM-DD -> expenses


class MonthTotal(ApiModel):
    month: str
    expenses: float
    income: float


class LedgerYear(ApiModel):
    year: int
    currency: str
    months: list[MonthTotal]
    by_category: list[CategoryTotal]
    categories: list[str]  # all categories used (suggestions)

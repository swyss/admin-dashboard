"""Ledger: one Markdown table per month (`YYYY/YYYY-MM.md`) in its own repository.

| Datum | Beschreibung | Kategorie | Art | Betrag | Konto | ID |
|---|---|---|---|---:|---|---|
| 2026-12-19 | Wocheneinkauf | Lebensmittel | Ausgabe | 142.35 | Karte | 1a2b3c4d |
"""

from __future__ import annotations

import datetime as dt
import re
from collections import defaultdict
from decimal import Decimal, InvalidOperation

from app.core.errors import AppError, not_found
from app.models.repos import CategoryTotal, LedgerEntry, LedgerEntryInput, LedgerMonth, LedgerYear, MonthTotal
from app.services.gitrepo.git import Author, GitRepository
from app.services.gitrepo.markdown import cell, join_front_matter, new_id, split_front_matter, split_row

HEADER = ["Datum", "Beschreibung", "Kategorie", "Art", "Betrag", "Konto", "ID"]
KINDS = {"Ausgabe": "expense", "Einnahme": "income", "expense": "expense", "income": "income"}
KIND_LABEL = {"expense": "Ausgabe", "income": "Einnahme"}
MONTH_NAMES = [
    "Januar",
    "Februar",
    "März",
    "April",
    "Mai",
    "Juni",
    "Juli",
    "August",
    "September",
    "Oktober",
    "November",
    "Dezember",
]
DEFAULT_CATEGORIES = [
    "Lebensmittel",
    "Haushalt",
    "Wohnen",
    "Mobilität",
    "Gesundheit",
    "Freizeit",
    "Restaurant",
    "Reisen",
    "Abos",
    "Sonstiges",
]
_MONTH = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
_ID = re.compile(r"^[a-z0-9]{4,16}$")
CENT = Decimal("0.01")


def month_path(month: str) -> str:
    if not _MONTH.match(month):
        raise AppError(400, "VALIDATION_ERROR", "month must be YYYY-MM")
    return f"{month[:4]}/{month}.md"


def parse_month(text: str) -> list[LedgerEntry]:
    _, body = split_front_matter(text)
    entries = []
    for line in body.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = split_row(line)
        if len(cells) < 7 or cells[0] == HEADER[0] or set(cells[0]) <= set("-: "):
            continue
        try:
            amount = Decimal(cells[4].replace("'", "").replace(",", "."))
            entries.append(
                LedgerEntry(
                    id=cells[6] if _ID.match(cells[6]) else new_id(),
                    date=dt.date.fromisoformat(cells[0]),
                    description=cells[1] or "-",
                    category=cells[2] or "Sonstiges",
                    kind=KINDS.get(cells[3], "expense"),
                    amount=float(abs(amount)),
                    account=cells[5],
                )
            )
        except (ValueError, InvalidOperation):
            continue  # hand-edited rows that do not parse are skipped (logged by the caller as missing)
    return sorted(entries, key=lambda e: (e.date, e.id))


def format_month(month: str, currency: str, entries: list[LedgerEntry]) -> str:
    year, number = int(month[:4]), int(month[5:])
    lines = [
        f"# {MONTH_NAMES[number - 1]} {year}",
        "",
        "| " + " | ".join(HEADER) + " |",
        "|---|---|---|---|---:|---|---|",
    ]
    for e in sorted(entries, key=lambda e: (e.date, e.id)):
        amount = Decimal(str(e.amount)).quantize(CENT)
        values = [e.date.isoformat(), e.description, e.category, KIND_LABEL[e.kind], f"{amount}", e.account, e.id]
        lines.append("| " + " | ".join(cell(v) for v in values) + " |")
    return join_front_matter({"month": month, "currency": currency}, "\n".join(lines) + "\n")


def _totals(entries: list[LedgerEntry]) -> tuple[Decimal, Decimal, list[CategoryTotal]]:
    expenses = income = Decimal(0)
    by_category: dict[str, Decimal] = defaultdict(Decimal)
    for e in entries:
        amount = Decimal(str(e.amount))
        if e.kind == "income":
            income += amount
        else:
            expenses += amount
            by_category[e.category] += amount
    categories = [
        CategoryTotal(category=c, amount=float(a), share=float(a / expenses) if expenses else 0.0)
        for c, a in sorted(by_category.items(), key=lambda kv: -kv[1])
    ]
    return expenses, income, categories


class LedgerService:
    def __init__(self, repo: GitRepository, currency: str) -> None:
        self.repo = repo
        self.currency = currency

    def _entries(self, month: str) -> list[LedgerEntry]:
        try:
            return parse_month(self.repo.read(month_path(month)))
        except FileNotFoundError:
            return []

    def months(self) -> list[str]:
        found = []
        for path in self.repo.list_files():
            name = path.rsplit("/", 1)[-1][:-3]
            if _MONTH.match(name) and path == month_path(name):
                found.append(name)
        return sorted(found, reverse=True)

    def month(self, month: str) -> LedgerMonth:
        entries = self._entries(month)
        expenses, income, categories = _totals(entries)
        by_day: dict[str, float] = defaultdict(float)
        for e in entries:
            if e.kind == "expense":
                by_day[e.date.isoformat()] = round(by_day[e.date.isoformat()] + e.amount, 2)
        return LedgerMonth(
            month=month,
            currency=self.currency,
            entries=list(reversed(entries)),
            expenses=float(expenses),
            income=float(income),
            balance=float(income - expenses),
            by_category=categories,
            by_day=dict(sorted(by_day.items())),
        )

    def year(self, year: int) -> LedgerYear:
        all_entries: list[LedgerEntry] = []
        months = []
        for m in range(1, 13):
            key = f"{year}-{m:02d}"
            entries = self._entries(key)
            all_entries += entries
            expenses, income, _ = _totals(entries)
            months.append(MonthTotal(month=key, expenses=float(expenses), income=float(income)))
        _, _, categories = _totals(all_entries)
        used = {e.category for e in all_entries}
        return LedgerYear(
            year=year,
            currency=self.currency,
            months=months,
            by_category=categories,
            categories=sorted(used | set(DEFAULT_CATEGORIES), key=str.casefold),
        )

    def _write(self, month: str, entries: list[LedgerEntry], author: Author, message: str) -> None:
        self.repo.write(month_path(month), format_month(month, self.currency, entries), author, message)

    def add(self, data: LedgerEntryInput, author: Author) -> LedgerEntry:
        month = data.date.strftime("%Y-%m")
        entry = LedgerEntry(id=new_id(), **data.model_dump())
        with self.repo.lock:
            entries = self._entries(month)
            self._write(month, [*entries, entry], author, f"Buchung: {data.description} {data.amount:.2f}")
        return entry

    def update(self, month: str, entry_id: str, data: LedgerEntryInput, author: Author) -> LedgerEntry:
        target = data.date.strftime("%Y-%m")
        with self.repo.lock:
            entries = self._entries(month)
            if not any(e.id == entry_id for e in entries):
                raise not_found("Entry")
            updated = LedgerEntry(id=entry_id, **data.model_dump())
            remaining = [e for e in entries if e.id != entry_id]
            if target == month:
                self._write(month, [*remaining, updated], author, f"Buchung geändert: {data.description}")
            else:
                # Date moved to another month: both files change (two commits)
                self._write(month, remaining, author, f"Buchung verschoben nach {target}: {data.description}")
                self._write(
                    target,
                    [*self._entries(target), updated],
                    author,
                    f"Buchung verschoben von {month}: {data.description}",
                )
        return updated

    def delete(self, month: str, entry_id: str, author: Author) -> None:
        with self.repo.lock:
            entries = self._entries(month)
            remaining = [e for e in entries if e.id != entry_id]
            if len(remaining) == len(entries):
                raise not_found("Entry")
            self._write(month, remaining, author, f"Buchung gelöscht: {entry_id}")

    # -- Demo data ----------------------------------------------------------------
    def seed_demo(self) -> bool:
        if self.months():
            return False
        system = Author("modular-admin", "system")
        today = dt.date.today()
        first = today.replace(day=1)
        previous = (first - dt.timedelta(days=1)).replace(day=1)
        rows = [
            (first, "Lohn", "Einkommen", 6200.0, "income", "Konto"),
            (first, "Miete", "Wohnen", 1850.0, "expense", "Konto"),
            (first + dt.timedelta(days=2), "Wocheneinkauf", "Lebensmittel", 142.35, "expense", "Karte"),
            (first + dt.timedelta(days=4), "Halbtax", "Mobilität", 190.0, "expense", "Karte"),
            (first + dt.timedelta(days=6), "Pizza", "Restaurant", 48.0, "expense", "Twint"),
            (first + dt.timedelta(days=8), "Krankenkasse", "Gesundheit", 412.6, "expense", "Konto"),
            (first + dt.timedelta(days=9), "Streaming", "Abos", 18.9, "expense", "Karte"),
            (previous, "Lohn", "Einkommen", 6200.0, "income", "Konto"),
            (previous, "Miete", "Wohnen", 1850.0, "expense", "Konto"),
            (previous + dt.timedelta(days=12), "Skiabo", "Freizeit", 640.0, "expense", "Karte"),
            (previous + dt.timedelta(days=15), "Wocheneinkauf", "Lebensmittel", 131.2, "expense", "Karte"),
        ]
        for date, description, category, amount, kind, account in rows:
            if date <= today:
                self.add(
                    LedgerEntryInput(
                        date=date, description=description, category=category, amount=amount, kind=kind, account=account
                    ),
                    system,
                )
        return True

"""Relationship dashboard: date logic, balance, moods and API permissions."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date

import pytest
from app.main import create_app
from app.models.relationship import Expense
from app.services.relationship import balance, next_occurrence, together_stats
from fastapi.testclient import TestClient

from tests.conftest import ADMIN, VIEWER, XHR, login, make_context, make_settings

API = "/api/v1/relationship"


def test_next_occurrence_and_leap_day() -> None:
    today = date(2027, 3, 1)
    assert next_occurrence(date(2020, 2, 29), date(2027, 2, 1), True) == date(2027, 2, 28)
    assert next_occurrence(date(2020, 2, 29), today, True) == date(2028, 2, 29)
    assert next_occurrence(date(2027, 1, 5), today, False) == date(2027, 1, 5)


def test_together_stats() -> None:
    stats = together_stats(date(2020, 6, 15), date(2026, 12, 20))
    assert (stats.years, stats.months, stats.remaining_days) == (6, 6, 5)
    assert stats.days == 2379 and stats.next_milestone_days == 3000
    assert stats.next_anniversary == date(2027, 6, 15) and stats.days_to_anniversary == 177


def test_balance_with_uneven_shares() -> None:
    def exp(amount: float, by: str, share: int, settled: bool = False) -> Expense:
        return Expense(
            id=1, title="x", amount=amount, paid_by=by, share_a=share, date=date(2026, 1, 1), settled=settled
        )

    result = balance([exp(100, "a", 50), exp(30, "b", 100), exp(999, "b", 50, settled=True)])
    assert result.total == 130 and result.open_count == 2
    # A paid 100, owes 50 + 30 = 80 -> B owes A 20
    assert result.balance == 20.0


@pytest.fixture
def client() -> Iterator[TestClient]:
    settings = make_settings()
    with TestClient(create_app(settings, make_context(settings), start_simulator=False)) as c:
        yield c


def test_overview_with_demo_data(client: TestClient) -> None:
    login(client, VIEWER)
    body = client.get(API).json()
    assert body["profile"]["partnerA"] == "Alex" and body["stats"]["years"] == 6
    assert body["dates"][0]["daysUntil"] >= 0
    assert len(body["notes"]) == 3 and body["notes"][0]["pinned"] is True
    assert body["balance"]["openCount"] == 6
    assert len(body["moods"]) == 27


def test_viewer_cannot_edit(client: TestClient) -> None:
    login(client, VIEWER)
    assert client.post(f"{API}/notes", json={"text": "hi"}, headers=XHR).status_code == 403


def test_crud_and_mood_upsert(client: TestClient) -> None:
    login(client, ADMIN)
    note = client.post(f"{API}/notes", json={"text": "Hallo", "color": "pink"}, headers=XHR).json()
    assert note["author"] == "Administrator"
    assert client.patch(f"{API}/notes/{note['id']}", json={"pinned": True}, headers=XHR).json()["pinned"] is True
    assert client.delete(f"{API}/notes/{note['id']}", headers=XHR).status_code == 204
    assert client.delete(f"{API}/notes/{note['id']}", headers=XHR).status_code == 404

    idea = client.post(
        f"{API}/ideas", json={"title": "Paragliding", "category": "experience", "cost": 3}, headers=XHR
    ).json()
    done = client.patch(f"{API}/ideas/{idea['id']}", json={"done": True}, headers=XHR).json()
    assert done["done"] and done["doneAt"]

    expense = {"title": "Essen", "amount": 10.005, "paidBy": "b", "date": "2026-12-01"}
    assert client.post(f"{API}/expenses", json=expense, headers=XHR).json()["amount"] == 10.01
    assert client.post(f"{API}/expenses", json={**expense, "amount": -1}, headers=XHR).status_code == 400
    assert client.post(f"{API}/expenses/settle", headers=XHR).status_code == 204
    assert client.get(API).json()["balance"]["openCount"] == 0

    first = client.put(f"{API}/moods", json={"partner": "b", "mood": 2}, headers=XHR).json()
    second = client.put(f"{API}/moods", json={"partner": "b", "mood": 5, "note": "besser"}, headers=XHR).json()
    assert first["date"] == second["date"]
    moods = [m for m in client.get(API).json()["moods"] if m["partner"] == "b" and m["date"] == first["date"]]
    assert len(moods) == 1 and moods[0]["mood"] == 5
    assert client.put(f"{API}/moods", json={"partner": "c", "mood": 3}, headers=XHR).status_code == 400

    future = client.put(
        f"{API}/profile", json={"partnerA": "A", "partnerB": "B", "togetherSince": "2999-01-01"}, headers=XHR
    )
    assert future.status_code == 400
    date_item = client.post(
        f"{API}/dates", json={"title": "Reise", "date": "2027-05-01", "kind": "trip", "yearly": False}, headers=XHR
    )
    assert date_item.status_code == 201 and date_item.json()["years"] is None

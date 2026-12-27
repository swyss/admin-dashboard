"""Notes, tasks and ledger: file formats and API (each in its own temporary repository)."""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterator

import pytest
from app.main import create_app
from app.models.repos import LedgerEntry, TaskItem, TaskList
from app.services.ledger import format_month, parse_month
from app.services.tasks import format_list, format_task, parse_list, parse_task
from fastapi.testclient import TestClient

from tests.conftest import ADMIN, VIEWER, XHR, login, make_context, make_settings


@pytest.fixture
def client() -> Iterator[TestClient]:
    settings = make_settings()
    with TestClient(create_app(settings, make_context(settings), start_simulator=False)) as c:
        login(c, ADMIN)
        yield c


# -----------------------------------------------------------------------------
# Formats
# -----------------------------------------------------------------------------
def test_task_line_round_trip() -> None:
    item = parse_task("- [x] Milch kaufen !high @2026-12-24 #einkauf #coop <!-- id:abcd1234 -->")
    assert item == TaskItem(
        id="abcd1234",
        text="Milch kaufen",
        done=True,
        priority="high",
        due=dt.date(2026, 12, 24),
        tags=["einkauf", "coop"],
    )
    assert parse_task(format_task(item)) == item
    handwritten = parse_task("- [ ] ohne id")
    assert handwritten is not None and handwritten.id  # ids are assigned to hand-written lines
    again = parse_task("- [ ] ohne id")
    assert again is not None and again.id == handwritten.id  # stable across reads
    twins = parse_list("x", "- [ ] gleich\n- [ ] gleich\n")
    assert len({i.id for i in twins.items}) == 2
    assert parse_task("kein task") is None


def test_task_list_keeps_description() -> None:
    text = "---\ntitle: Einkauf\n---\n# Einkauf\n\nFür Samstag\n\n- [ ] Brot <!-- id:aaaa1111 -->\n"
    tl = parse_list("einkauf", text)
    assert (tl.title, tl.description, tl.open) == ("Einkauf", "Für Samstag", 1)
    again = parse_list("einkauf", format_list(tl, {}))
    assert again.model_dump() == tl.model_dump()
    assert isinstance(again, TaskList)


def test_ledger_table_round_trip_with_pipes() -> None:
    entries = [
        LedgerEntry(
            id="aaaa1111", date=dt.date(2026, 12, 3), description="A | B", category="Lebensmittel", amount=12.5
        ),
        LedgerEntry(
            id="bbbb2222",
            date=dt.date(2026, 12, 1),
            description="Lohn",
            category="Einkommen",
            amount=6200,
            kind="income",
        ),
    ]
    text = format_month("2026-12", "CHF", entries)
    assert "| 2026-12-03 | A \\| B | Lebensmittel | Ausgabe | 12.50 |" in text
    assert parse_month(text) == sorted(entries, key=lambda e: e.date)
    assert parse_month(text + "| kaputt | x | y | z | abc | k | id |\n") == sorted(entries, key=lambda e: e.date)


# -----------------------------------------------------------------------------
# API
# -----------------------------------------------------------------------------
def test_repository_status(client: TestClient) -> None:
    repos = {r["key"]: r for r in client.get("/api/v1/repos").json()}
    assert set(repos) == {"notes", "tasks", "ledger", "calendar"}
    assert repos["notes"]["state"] == "local" and repos["notes"]["files"] >= 4
    assert client.post("/api/v1/repos/notes/sync", headers=XHR).json()["error"]["code"] == "NO_REMOTE"


def test_notes_crud_history_and_conflict(client: TestClient) -> None:
    notes = client.get("/api/v1/notes").json()
    assert "Willkommen" in [n["title"] for n in notes]
    assert "README.md" not in [n["path"] for n in notes]
    assert client.get("/api/v1/notes/folders").json() == ["projekte", "rezepte"]
    assert client.get("/api/v1/notes", params={"q": "mehl"}).json()[0]["title"] == "Zopf"

    created = client.post(
        "/api/v1/notes", json={"folder": "ideen", "title": "Grüezi Welt", "tags": ["#test"]}, headers=XHR
    )
    assert created.status_code == 201
    note = created.json()
    assert note["path"] == "ideen/grueezi-welt.md" and note["tags"] == ["test"]
    duplicate = client.post("/api/v1/notes", json={"folder": "ideen", "title": "Grüezi Welt"}, headers=XHR).json()
    assert duplicate["path"] == "ideen/grueezi-welt-2.md"

    save = {"path": note["path"], "title": "Grüezi Welt", "content": "# Neu\n\nText", "tags": ["test"], "pinned": True}
    saved = client.put("/api/v1/notes/file", json={**save, "baseSha": note["sha"]}, headers=XHR).json()
    assert saved["pinned"] is True and saved["content"].startswith("# Neu")
    stale = client.put("/api/v1/notes/file", json={**save, "content": "alt", "baseSha": note["sha"]}, headers=XHR)
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "NOTE_CONFLICT"

    history = client.get("/api/v1/notes/history", params={"path": note["path"]}).json()
    assert len(history) == 2 and history[0]["author"] == "Administrator"
    old = client.get("/api/v1/notes/version", params={"path": note["path"], "commit": history[1]["sha"]}).json()
    assert old["content"].startswith("# Grüezi Welt")

    moved = client.post(
        "/api/v1/notes/move", json={"source": note["path"], "destination": "archiv/gruss.md"}, headers=XHR
    )
    assert moved.json()["folder"] == "archiv"
    assert client.delete("/api/v1/notes/file", params={"path": "archiv/gruss.md"}, headers=XHR).status_code == 204
    assert client.get("/api/v1/notes/file", params={"path": "archiv/gruss.md"}).status_code == 404


def test_notes_reject_traversal_and_viewers(client: TestClient) -> None:
    for path in ("../../etc/passwd.md", ".git/config.md", "x.txt"):
        assert client.get("/api/v1/notes/file", params={"path": path}).status_code == 400
    login(client, VIEWER)
    assert client.get("/api/v1/notes").status_code == 200
    assert client.post("/api/v1/notes", json={"title": "x"}, headers=XHR).status_code == 403
    assert client.post("/api/v1/tasks", json={"title": "x"}, headers=XHR).status_code == 403
    assert client.delete("/api/v1/ledger/entries/abcd1234", params={"month": "2026-12"}, headers=XHR).status_code == 403


def test_task_lists(client: TestClient) -> None:
    lists = {tl["slug"]: tl for tl in client.get("/api/v1/tasks").json()}
    assert {"einkauf", "haushalt"} <= set(lists) and lists["haushalt"]["done"] == 1
    tl = client.post("/api/v1/tasks", json={"title": "Ferien Packliste"}, headers=XHR).json()
    assert tl["slug"] == "ferien-packliste"
    url = f"/api/v1/tasks/{tl['slug']}"
    tl = client.post(
        f"{url}/items", json={"text": "Pass  \n einpacken", "priority": "high", "tags": ["reise"]}, headers=XHR
    ).json()
    item = tl["items"][0]
    assert item["text"] == "Pass einpacken" and item["priority"] == "high"
    tl = client.patch(
        f"{url}/items/{item['id']}", json={"done": True, "priority": "none", "due": "2027-01-10"}, headers=XHR
    ).json()
    assert tl["items"][0] | {"done": True, "priority": None, "due": "2027-01-10"} == tl["items"][0]
    tl = client.post(f"{url}/items", json={"text": "Sonnencreme"}, headers=XHR).json()
    ids = [i["id"] for i in tl["items"]]
    tl = client.put(f"{url}/order", json={"ids": list(reversed(ids))}, headers=XHR).json()
    assert [i["text"] for i in tl["items"]] == ["Sonnencreme", "Pass einpacken"]
    assert client.put(f"{url}/order", json={"ids": ids[:1]}, headers=XHR).status_code == 400
    assert client.post(f"{url}/clear-done", headers=XHR).json()["done"] == 0
    assert client.delete(f"{url}/items/zzzz9999", headers=XHR).status_code == 404
    assert client.delete(url, headers=XHR).status_code == 204
    assert client.patch("/api/v1/tasks/../x", json={}, headers=XHR).status_code in (400, 404)


def test_ledger(client: TestClient) -> None:
    months = client.get("/api/v1/ledger/months").json()
    assert months and months[0] == dt.date.today().strftime("%Y-%m")
    current = client.get("/api/v1/ledger", params={"month": months[0]}).json()
    assert current["income"] == 6200 and current["expenses"] > 1850
    assert current["byCategory"][0]["category"] == "Wohnen"

    body = {
        "date": "2026-11-15",
        "description": "Velo | Service",
        "category": "Mobilität",
        "amount": 89.955,
        "account": "Karte",
    }
    entry = client.post("/api/v1/ledger/entries", json=body, headers=XHR).json()
    assert entry["amount"] == 89.96
    november = client.get("/api/v1/ledger", params={"month": "2026-11"}).json()
    assert any(e["description"] == "Velo | Service" for e in november["entries"])

    moved = client.put(
        f"/api/v1/ledger/entries/{entry['id']}",
        params={"month": "2026-11"},
        json={**body, "date": "2026-10-02"},
        headers=XHR,
    )
    assert moved.status_code == 200
    assert not any(
        e["id"] == entry["id"] for e in client.get("/api/v1/ledger", params={"month": "2026-11"}).json()["entries"]
    )
    year = client.get("/api/v1/ledger/year", params={"year": 2026}).json()
    assert year["months"][9]["expenses"] == 89.96 and "Lebensmittel" in year["categories"]
    gone = client.delete(f"/api/v1/ledger/entries/{entry['id']}", params={"month": "2026-10"}, headers=XHR)
    assert gone.status_code == 204
    assert client.get("/api/v1/ledger", params={"month": "2026-13"}).status_code == 400
    assert client.post("/api/v1/ledger/entries", json={**body, "amount": 0}, headers=XHR).status_code == 400

from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient

from tests.conftest import ADMIN, VIEWER, login

RANGE = {"start": "2026-12-01T00:00:00+01:00", "end": "2027-01-01T00:00:00+01:00"}


def test_status_reports_demo_provider(client: TestClient) -> None:
    login(client, VIEWER)
    status = client.get("/api/v1/home/status").json()
    assert status["provider"] == "demo" and status["connected"] is True


def test_events_validate_range_and_ids(client: TestClient) -> None:
    login(client, VIEWER)
    assert (
        client.get(
            "/api/v1/home/events", params={"start": "2026-12-01T00:00:00", "end": "2026-12-02T00:00:00"}
        ).status_code
        == 400
    )
    too_long = {"start": "2026-01-01T00:00:00Z", "end": "2026-12-01T00:00:00Z"}
    assert client.get("/api/v1/home/events", params=too_long).status_code == 400
    bad_cal = client.get("/api/v1/home/events", params={**RANGE, "calendar": "../../api/states"})
    assert bad_cal.status_code == 400


def test_calendars_and_events(client: TestClient) -> None:
    login(client, VIEWER)
    cals = client.get("/api/v1/home/calendars").json()
    assert {c["id"] for c in cals} >= {"calendar.familie", "calendar.arbeit"}
    # Demo events are generated around the current month
    today = date.today()
    params = {
        "start": f"{today.replace(day=1).isoformat()}T00:00:00+00:00",
        "end": f"{(today.replace(day=1) + timedelta(days=40)).isoformat()}T00:00:00+00:00",
        "calendar": "calendar.abfall",
    }
    events = client.get("/api/v1/home/events", params=params).json()
    assert events and all(e["calendarId"] == "calendar.abfall" and e["allDay"] for e in events)


def test_todo_read_and_admin_only_writes(client: TestClient) -> None:
    headers = login(client, VIEWER)
    lists = client.get("/api/v1/home/todo").json()
    assert {lst["id"] for lst in lists} == {"todo.einkauf", "todo.haushalt"}
    assert (
        client.post("/api/v1/home/todo/todo.einkauf/items", json={"summary": "Eier"}, headers=headers).status_code
        == 403
    )

    headers = login(client, ADMIN)
    created = client.post(
        "/api/v1/home/todo/todo.einkauf/items", json={"summary": "Eier", "due": "2026-12-24"}, headers=headers
    )
    assert created.status_code == 201
    item = created.json()
    assert item["status"] == "needs_action" and item["due"] == "2026-12-24"

    done = client.patch(
        f"/api/v1/home/todo/todo.einkauf/items/{item['id']}", json={"status": "completed"}, headers=headers
    )
    assert done.json()["status"] == "completed"
    assert (
        client.patch(f"/api/v1/home/todo/todo.einkauf/items/{item['id']}", json={}, headers=headers).status_code == 400
    )
    assert client.delete(f"/api/v1/home/todo/todo.einkauf/items/{item['id']}", headers=headers).status_code == 204
    assert client.delete(f"/api/v1/home/todo/todo.einkauf/items/{item['id']}", headers=headers).status_code == 404


def test_todo_validation(client: TestClient) -> None:
    headers = login(client, ADMIN)
    assert client.post("/api/v1/home/todo/todo.einkauf/items", json={"summary": ""}, headers=headers).status_code == 400
    assert client.post("/api/v1/home/todo/sensor.x/items", json={"summary": "x"}, headers=headers).status_code == 400
    assert client.get("/api/v1/home/todo/todo.unknown/items").status_code == 404


def test_weather(client: TestClient) -> None:
    login(client, VIEWER)
    weather = client.get("/api/v1/home/weather").json()
    assert weather["location"] == "Zürich"
    assert len(weather["daily"]) == 7 and len(weather["hourly"]) == 24
    assert weather["daily"][0]["templow"] < weather["daily"][0]["temperature"]


def test_plants_crud_and_care(client: TestClient) -> None:
    headers = login(client, ADMIN)
    plants = client.get("/api/v1/home/plants").json()
    assert len(plants) == 5
    monstera = next(p for p in plants if p["name"] == "Monstera")
    assert monstera["sensor"]["moisture"] is not None  # demo sensor reading

    new = {
        "name": "Orchidee",
        "species": "Phalaenopsis",
        "location": "Bad",
        "wateringIntervalDays": 7,
        "lastWatered": (date.today() - timedelta(days=8)).isoformat(),
    }
    created = client.post("/api/v1/home/plants", json=new, headers=headers)
    assert created.status_code == 201
    plant = created.json()
    assert plant["health"] == "thirsty" and plant["daysUntilWatering"] == -1

    watered = client.post(f"/api/v1/home/plants/{plant['id']}/water", headers=headers).json()
    assert watered["lastWatered"] == date.today().isoformat() and watered["daysUntilWatering"] == 7
    assert watered["health"] == "needs_fertilizer"
    fertilized = client.post(f"/api/v1/home/plants/{plant['id']}/fertilize", headers=headers).json()
    assert fertilized["health"] == "ok"

    history = client.get(f"/api/v1/home/plants/{plant['id']}/history").json()
    assert [h["action"] for h in history][:2] in (["fertilize", "water"], ["water", "fertilize"])

    updated = client.put(
        f"/api/v1/home/plants/{plant['id']}", json={**new, "name": "Orchidee 2", "lastWatered": None}, headers=headers
    )
    assert updated.status_code == 400  # lastWatered not allowed on update (extra=forbid)
    body = {k: v for k, v in new.items() if k != "lastWatered"}
    updated = client.put(f"/api/v1/home/plants/{plant['id']}", json={**body, "name": "Orchidee 2"}, headers=headers)
    assert updated.json()["name"] == "Orchidee 2"

    assert client.delete(f"/api/v1/home/plants/{plant['id']}", headers=headers).status_code == 204
    assert client.get(f"/api/v1/home/plants/{plant['id']}").status_code == 404
    assert client.post(f"/api/v1/home/plants/{plant['id']}/water", headers=headers).status_code == 404


def test_plant_validation_and_rbac(client: TestClient) -> None:
    headers = login(client, ADMIN)
    bad = {"name": "X", "wateringIntervalDays": 7, "moistureMin": 60, "moistureMax": 20}
    assert client.post("/api/v1/home/plants", json=bad, headers=headers).status_code == 400
    bad_entity = {"name": "X", "wateringIntervalDays": 7, "sensorEntityId": "http://evil"}
    assert client.post("/api/v1/home/plants", json=bad_entity, headers=headers).status_code == 400
    headers = login(client, VIEWER)
    assert client.post("/api/v1/home/plants/1/water", headers=headers).status_code == 403

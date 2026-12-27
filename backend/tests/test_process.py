"""Process simulation: sequence, controllers, interlocks and API permissions."""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterator

import pytest
from app.core.errors import AppError
from app.main import create_app
from app.models.process import LoopUpdate
from app.services.process import ProcessConfig, ProcessSimulator
from fastapi.testclient import TestClient

from tests.conftest import ADMIN, VIEWER, XHR, login, make_context, make_settings

NOW = dt.datetime(2026, 12, 20, 12, 0, tzinfo=dt.UTC)


def simulator(**config: object) -> ProcessSimulator:
    return ProcessSimulator(ProcessConfig(**config), clock=lambda: NOW)  # type: ignore[arg-type]


def run_until(sim: ProcessSimulator, predicate: object, limit_s: int = 20_000) -> int:
    """Advances in simulated seconds (time factor 1) until predicate(sim) is true."""
    assert callable(predicate)
    for second in range(limit_s):
        if predicate(sim):
            return second
        sim.tick(1.0)
    raise AssertionError("condition not reached")


def test_full_batch_runs_through_all_steps() -> None:
    sim = simulator(time_factor=1, hold_seconds=30, fill_level=50)
    sim.command("start", "op")
    assert sim.snapshot().batch.state == "running"
    run_until(sim, lambda s: s.seq.step == 2)
    assert sim.level >= 50
    run_until(sim, lambda s: s.seq.step == 3)
    run_until(sim, lambda s: s.seq.step == 4)
    assert sim.plant.temperature >= 64.5  # target 65 °C
    run_until(sim, lambda s: s.seq.step == 5)
    run_until(sim, lambda s: s.seq.step == 6)
    assert sim.plant.temperature <= 32
    run_until(sim, lambda s: s.seq.batch_state == "complete")
    state = sim.snapshot()
    assert state.batch.produced > 30
    assert all(p.state == "done" for p in state.batch.phases)
    assert state.events[0].message.startswith("Charge B-0001 abgeschlossen")
    # A completed batch can be followed by the next one
    sim.command("start", "op")
    assert sim.batch_id == "B-0002"


def test_temperature_controller_does_not_overshoot_much() -> None:
    sim = simulator(time_factor=1, target_temperature=70)
    sim.command("start", "op")
    run_until(sim, lambda s: s.seq.step == 4)
    peak = sim.plant.temperature
    for _ in range(60):
        sim.tick(1.0)
        peak = max(peak, sim.plant.temperature)
    assert peak < 73


def test_hold_freezes_the_step_time() -> None:
    sim = simulator(time_factor=1)
    sim.command("start", "op")
    sim.tick(10)
    sim.command("hold", "op")
    before = sim.seq.step_time
    sim.tick(30)
    assert sim.seq.step_time == before
    assert sim.plant.feed_flow < 0.1  # pump stopped while held
    assert sim.snapshot().batch.phases[0].state == "held"
    sim.command("resume", "op")
    sim.tick(5)
    assert sim.seq.step_time > before


def test_commands_are_validated() -> None:
    sim = simulator()
    with pytest.raises(AppError) as err:
        sim.command("hold", "op")
    assert err.value.code == "PROCESS_NOT_RUNNING"
    sim.command("start", "op")
    with pytest.raises(AppError):
        sim.command("start", "op")
    sim.command("abort", "op")
    snapshot = sim.snapshot()
    assert snapshot.steps[1].state == "error"
    with pytest.raises(AppError) as err:
        sim.command("start", "op")
    assert err.value.code == "PROCESS_ABORTED"
    sim.command("reset", "op")
    assert sim.snapshot().batch.state == "idle"


def test_start_interlock_and_bypass() -> None:
    sim = simulator()
    sim.plant.silo_level = 5
    sim.plant.silo_filling = False
    with pytest.raises(AppError) as err:
        sim.command("start", "op")
    assert err.value.code == "INTERLOCK"
    sim.set_bypass("silo", True, "admin")
    assert next(i for i in sim.start_interlocks() if i.id == "silo").bypassed
    sim.command("start", "op")
    with pytest.raises(AppError):
        sim.set_bypass("unknown", True, "admin")


def test_manual_mode_and_ranges() -> None:
    sim = simulator()
    with pytest.raises(AppError) as err:
        sim.update_loop("TIC-101", LoopUpdate(out=50), "op")
    assert err.value.code == "NOT_MANUAL"
    with pytest.raises(AppError):
        sim.update_loop("TIC-101", LoopUpdate(sp=150), "op")
    loop = sim.update_loop("TIC-101", LoopUpdate(mode="manual", out=40), "op")
    assert (loop.mode, loop.out) == ("manual", 40)
    assert sim.events[0].message == "TIC-101: Betriebsart manual, OUT 40 %"
    with pytest.raises(AppError):
        sim.update_loop("XIC-999", LoopUpdate(sp=1), "op")


def test_disabled_simulation_does_not_advance_and_blocks_start() -> None:
    sim = simulator(enabled=False)
    with pytest.raises(AppError):
        sim.command("start", "op")
    sim.configure(ProcessConfig(enabled=True, target_temperature=55))
    sim.command("start", "op")
    assert sim.tic.sp == 55
    sim.configure(ProcessConfig(enabled=False))
    sim.tick(100)
    assert sim.seq.step_time == 0


def test_estimated_end_uses_the_time_factor() -> None:
    sim = simulator(time_factor=10, hold_seconds=100)
    sim.command("start", "op")
    end = sim.snapshot().batch.estimated_end
    assert end is not None
    planned = 420 + 40 + 600 + 100 + 500 + 400
    assert end == NOW + dt.timedelta(seconds=planned / 10)


# -----------------------------------------------------------------------------
# API
# -----------------------------------------------------------------------------
@pytest.fixture
def client() -> Iterator[TestClient]:
    settings = make_settings()
    with TestClient(create_app(settings, make_context(settings), start_simulator=False)) as c:
        yield c


def test_api_permissions_and_flow(client: TestClient) -> None:
    login(client, VIEWER)
    state = client.get("/api/v1/process").json()
    assert state["batch"]["state"] == "idle"
    assert {loop["tag"] for loop in state["loops"]} == {"FIC-101", "TIC-101"}
    assert client.post("/api/v1/process/command", json={"command": "start"}, headers=XHR).status_code == 403
    assert client.put("/api/v1/process/loops/TIC-101", json={"sp": 60}, headers=XHR).status_code == 403

    login(client, ADMIN)
    started = client.post("/api/v1/process/command", json={"command": "start"}, headers=XHR)
    assert started.status_code == 200 and started.json()["batch"]["state"] == "running"
    assert client.post("/api/v1/process/command", json={"command": "start"}, headers=XHR).status_code == 409
    loop = client.put("/api/v1/process/loops/TIC-101", json={"sp": 70.5}, headers=XHR)
    assert loop.json()["sp"] == 70.5
    assert client.put("/api/v1/process/loops/TIC-101", json={"sp": 500}, headers=XHR).status_code == 400
    assert client.put("/api/v1/process/loops/bad", json={"sp": 1}, headers=XHR).status_code == 400
    bypass = client.put("/api/v1/process/interlocks/silo", json={"bypassed": True}, headers=XHR)
    assert bypass.status_code == 200
    assert client.post("/api/v1/process/command", json={"command": "explode"}, headers=XHR).status_code == 400

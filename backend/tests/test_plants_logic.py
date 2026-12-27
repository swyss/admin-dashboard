from __future__ import annotations

from datetime import date

from app.models.home import PlantHealth, PlantSensor
from app.services.home.plants import evaluate_health

ROW = {"moisture_min": 20, "moisture_max": 60, "watering_interval_days": 7, "fertilize_interval_days": 30}
TODAY = date(2026, 12, 12)


def row(**kw: object) -> dict[str, object]:
    return {
        **ROW,
        "last_watered_at": "2026-12-10T08:00:00+00:00",
        "last_fertilized_at": "2026-12-01T08:00:00+00:00",
        **kw,
    }


def test_sensor_overrides_schedule() -> None:
    assert evaluate_health(row(), PlantSensor(moisture=10), TODAY) is PlantHealth.THIRSTY
    assert evaluate_health(row(), PlantSensor(moisture=75), TODAY) is PlantHealth.OVERWATERED
    assert (
        evaluate_health(row(last_watered_at="2026-11-01T00:00:00+00:00"), PlantSensor(moisture=40), TODAY)
        is PlantHealth.OK
    )


def test_schedule_without_sensor() -> None:
    assert evaluate_health(row(), None, TODAY) is PlantHealth.OK
    assert evaluate_health(row(last_watered_at="2026-12-05T00:00:00+00:00"), None, TODAY) is PlantHealth.THIRSTY
    assert evaluate_health(row(last_watered_at=None), None, TODAY) is PlantHealth.UNKNOWN
    assert evaluate_health(row(last_fertilized_at=None), None, TODAY) is PlantHealth.NEEDS_FERTILIZER

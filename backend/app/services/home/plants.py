"""Plant repository (SQLAlchemy Core) and care logic."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import Select, and_, delete, func, insert, select, update
from sqlalchemy.exc import IntegrityError

from app.models.home import CareAction, Plant, PlantCreate, PlantHealth, PlantSensor, PlantUpdate
from app.services.db import Database, care_log, plants

_COLUMNS = (
    "name",
    "species",
    "location",
    "watering_interval_days",
    "fertilize_interval_days",
    "moisture_min",
    "moisture_max",
    "light",
    "notes",
    "sensor_entity_id",
)


def _last(action: str) -> Any:
    return (
        select(func.max(care_log.c.at))
        .where(and_(care_log.c.plant_id == plants.c.id, care_log.c.action == action))
        .scalar_subquery()
    )


def _select() -> Select[Any]:
    return select(
        plants,
        _last("water").label("last_watered_at"),
        _last("fertilize").label("last_fertilized_at"),
    )


class PlantRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    def all(self) -> list[dict[str, Any]]:
        with self._db.begin() as conn:
            rows = conn.execute(_select().order_by(plants.c.location, plants.c.name)).mappings()
            return [dict(r) for r in rows]

    def get(self, plant_id: int) -> dict[str, Any] | None:
        with self._db.begin() as conn:
            row = conn.execute(_select().where(plants.c.id == plant_id)).mappings().first()
            return dict(row) if row else None

    def create(self, data: PlantCreate, by: str) -> int:
        values = data.model_dump(include=set(_COLUMNS))
        with self._db.begin() as conn:
            plant_id = int(conn.execute(insert(plants).values(**values).returning(plants.c.id)).scalar_one())
            if data.last_watered:
                at = datetime.combine(data.last_watered, datetime.min.time(), UTC)
                conn.execute(insert(care_log).values(plant_id=plant_id, action="water", at=at, by=by))
            return plant_id

    def update(self, plant_id: int, data: PlantUpdate) -> bool:
        values = data.model_dump(include=set(_COLUMNS))
        with self._db.begin() as conn:
            return conn.execute(update(plants).where(plants.c.id == plant_id).values(**values)).rowcount > 0

    def delete(self, plant_id: int) -> bool:
        with self._db.begin() as conn:
            return conn.execute(delete(plants).where(plants.c.id == plant_id)).rowcount > 0

    def log(self, plant_id: int, action: str, by: str, at: datetime) -> CareAction | None:
        try:
            with self._db.begin() as conn:
                conn.execute(insert(care_log).values(plant_id=plant_id, action=action, at=at, by=by))
        except IntegrityError:  # unknown plant (FK)
            return None
        return CareAction.model_validate({"action": action, "plant_id": plant_id, "at": at, "by": by})

    def history(self, plant_id: int, limit: int = 20) -> list[CareAction]:
        query = (
            select(care_log.c.plant_id, care_log.c.action, care_log.c.at, care_log.c.by)
            .where(care_log.c.plant_id == plant_id)
            .order_by(care_log.c.at.desc(), care_log.c.id.desc())
            .limit(limit)
        )
        with self._db.begin() as conn:
            rows = conn.execute(query).mappings().all()
        return [CareAction.model_validate({**r, "at": _aware(r["at"])}) for r in rows]

    def count(self) -> int:
        with self._db.begin() as conn:
            return int(conn.execute(select(func.count()).select_from(plants)).scalar_one())


def _aware(value: datetime | str | None) -> datetime | None:
    """Normalises driver values (naive datetimes or ISO strings) to UTC-aware datetimes."""
    if value is None:
        return None
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _to_date(value: datetime | str | None) -> date | None:
    aware = _aware(value)
    return aware.date() if aware else None


def evaluate_health(row: dict[str, Any], sensor: PlantSensor | None, today: date) -> PlantHealth:
    """Sensor readings win over the schedule; fertilizer is the lowest priority."""
    moisture = sensor.moisture if sensor else None
    if moisture is not None:
        if moisture < row["moisture_min"]:
            return PlantHealth.THIRSTY
        if moisture > row["moisture_max"]:
            return PlantHealth.OVERWATERED
    last_watered = _to_date(row.get("last_watered_at"))
    if moisture is None:
        if last_watered is None:
            return PlantHealth.UNKNOWN
        if (today - last_watered).days >= row["watering_interval_days"]:
            return PlantHealth.THIRSTY
    last_fertilized = _to_date(row.get("last_fertilized_at"))
    if last_fertilized is None or (today - last_fertilized).days >= row["fertilize_interval_days"]:
        return PlantHealth.NEEDS_FERTILIZER
    return PlantHealth.OK


def to_plant(row: dict[str, Any], sensor: PlantSensor | None, today: date) -> Plant:
    last_watered = _to_date(row.get("last_watered_at"))
    next_watering = last_watered + timedelta(days=row["watering_interval_days"]) if last_watered else None
    return Plant(
        id=row["id"],
        **{c: row[c] for c in _COLUMNS},
        last_watered=last_watered,
        last_fertilized=_to_date(row.get("last_fertilized_at")),
        next_watering=next_watering,
        days_until_watering=(next_watering - today).days if next_watering else None,
        health=evaluate_health(row, sensor, today),
        sensor=sensor,
    )

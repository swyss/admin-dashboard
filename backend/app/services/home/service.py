"""Home dashboard service: combines the data provider with locally stored plants."""

from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.core.errors import not_found
from app.models.home import CareAction, Plant, PlantCreate, PlantUpdate
from app.services.db import Database

from .plants import PlantRepository, to_plant
from .provider import HomeProvider

DEMO_PLANTS = [
    dict(
        name="Monstera",
        species="Monstera deliciosa",
        location="Wohnzimmer",
        watering_interval_days=7,
        moisture_min=25,
        moisture_max=60,
        light="bright",
        sensor_entity_id="plant.monstera",
        water_ago=6,
    ),
    dict(
        name="Basilikum",
        species="Ocimum basilicum",
        location="Küche",
        watering_interval_days=2,
        moisture_min=35,
        moisture_max=70,
        light="direct",
        sensor_entity_id=None,
        water_ago=3,
    ),
    dict(
        name="Ficus",
        species="Ficus lyrata",
        location="Büro",
        watering_interval_days=10,
        moisture_min=20,
        moisture_max=55,
        light="bright",
        sensor_entity_id="plant.ficus",
        water_ago=2,
    ),
    dict(
        name="Kaktus",
        species="Echinopsis",
        location="Fensterbank",
        watering_interval_days=21,
        moisture_min=5,
        moisture_max=30,
        light="direct",
        sensor_entity_id=None,
        water_ago=8,
    ),
    dict(
        name="Efeutute",
        species="Epipremnum aureum",
        location="Schlafzimmer",
        watering_interval_days=7,
        moisture_min=25,
        moisture_max=65,
        light="low",
        sensor_entity_id="sensor.efeutute_moisture",
        water_ago=4,
    ),
]


class HomeService:
    def __init__(self, provider: HomeProvider, db: Database, timezone: str) -> None:
        self.provider = provider
        self.plants = PlantRepository(db)
        self.tz = ZoneInfo(timezone)

    def today(self) -> date:
        return datetime.now(self.tz).date()

    def seed_demo_plants(self) -> None:
        if self.plants.count() > 0:
            return
        for spec in DEMO_PLANTS:
            data = {k: v for k, v in spec.items() if k != "water_ago"}
            water_ago = spec["water_ago"]
            assert isinstance(water_ago, int)
            plant_id = self.plants.create(PlantCreate.model_validate(data), by="seed")
            self.plants.log(plant_id, "water", "seed", datetime.now(UTC) - timedelta(days=water_ago))
            self.plants.log(plant_id, "fertilize", "seed", datetime.now(UTC) - timedelta(days=water_ago * 3))

    # The repository is synchronous: database calls run in a worker thread
    async def list_plants(self) -> list[Plant]:
        rows = await asyncio.to_thread(self.plants.all)
        entity_ids = [r["sensor_entity_id"] for r in rows if r["sensor_entity_id"]]
        sensors = await self.provider.plant_sensors(entity_ids) if entity_ids else {}
        today = self.today()
        return [to_plant(r, sensors.get(r["sensor_entity_id"] or ""), today) for r in rows]

    async def get_plant(self, plant_id: int) -> Plant:
        row = await asyncio.to_thread(self.plants.get, plant_id)
        if row is None:
            raise not_found("Plant")
        sensors = await self.provider.plant_sensors([row["sensor_entity_id"]]) if row["sensor_entity_id"] else {}
        return to_plant(row, sensors.get(row["sensor_entity_id"] or ""), self.today())

    async def create_plant(self, data: PlantCreate, by: str) -> Plant:
        return await self.get_plant(await asyncio.to_thread(self.plants.create, data, by))

    async def update_plant(self, plant_id: int, data: PlantUpdate) -> Plant:
        if not await asyncio.to_thread(self.plants.update, plant_id, data):
            raise not_found("Plant")
        return await self.get_plant(plant_id)

    async def delete_plant(self, plant_id: int) -> None:
        if not await asyncio.to_thread(self.plants.delete, plant_id):
            raise not_found("Plant")

    async def care(self, plant_id: int, action: str, by: str) -> Plant:
        if await asyncio.to_thread(self.plants.log, plant_id, action, by, datetime.now(UTC)) is None:
            raise not_found("Plant")
        return await self.get_plant(plant_id)

    async def history(self, plant_id: int) -> list[CareAction]:
        if await asyncio.to_thread(self.plants.get, plant_id) is None:
            raise not_found("Plant")
        return await asyncio.to_thread(self.plants.history, plant_id)

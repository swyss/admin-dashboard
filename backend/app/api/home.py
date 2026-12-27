from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Path, Query, Response

from app.context import Ctx
from app.core.errors import AppError
from app.core.security import AdminUser, CurrentUser
from app.models.home import (
    CALENDAR_ID,
    TODO_ITEM_ID,
    TODO_LIST_ID,
    Calendar,
    CalendarEvent,
    CareAction,
    HomeStatus,
    Plant,
    PlantCreate,
    PlantUpdate,
    TodoCreate,
    TodoItem,
    TodoListInfo,
    TodoUpdate,
    Weather,
)
from app.services.weather.service import ProviderError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/home", tags=["home"])

MAX_RANGE_DAYS = 92
ListId = Annotated[str, Path(pattern=TODO_LIST_ID)]
ItemId = Annotated[str, Path(pattern=TODO_ITEM_ID)]
PlantId = Annotated[int, Path(ge=1, le=2**31)]


@router.get("/status", response_model=HomeStatus)
async def status(_user: CurrentUser, ctx: Ctx) -> HomeStatus:
    result = await ctx.home.provider.status()
    if not ctx.settings.home_assistant_enabled and ctx.weather is not None:
        # Weather comes from the free providers even without Home Assistant
        result.message = f"{result.message}; weather: Open-Meteo / MET Norway / MeteoAlarm"
    return result


# -----------------------------------------------------------------------------
# Calendar
# -----------------------------------------------------------------------------
@router.get("/calendars", response_model=list[Calendar])
async def calendars(_user: CurrentUser, ctx: Ctx) -> list[Calendar]:
    return await ctx.home.provider.calendars()


@router.get("/events", response_model=list[CalendarEvent])
async def events(
    _user: CurrentUser,
    ctx: Ctx,
    start: Annotated[datetime, Query(description="ISO 8601 with timezone")],
    end: Annotated[datetime, Query(description="ISO 8601 with timezone")],
    calendar: Annotated[list[str] | None, Query(max_length=20)] = None,
) -> list[CalendarEvent]:
    if start.tzinfo is None or end.tzinfo is None:
        raise AppError(400, "VALIDATION_ERROR", "start and end must include a timezone offset")
    if end <= start or end - start > timedelta(days=MAX_RANGE_DAYS):
        raise AppError(400, "VALIDATION_ERROR", f"Range must be positive and at most {MAX_RANGE_DAYS} days")
    if calendar and not all(re.fullmatch(CALENDAR_ID, c) for c in calendar):
        raise AppError(400, "VALIDATION_ERROR", "Invalid calendar id")
    return await ctx.home.provider.events(start, end, calendar)


# -----------------------------------------------------------------------------
# Todo (writes require admin)
# -----------------------------------------------------------------------------
@router.get("/todo", response_model=list[TodoListInfo])
async def todo_lists(_user: CurrentUser, ctx: Ctx) -> list[TodoListInfo]:
    return await ctx.home.provider.todo_lists()


@router.get("/todo/{list_id}/items", response_model=list[TodoItem])
async def todo_items(list_id: ListId, _user: CurrentUser, ctx: Ctx) -> list[TodoItem]:
    return await ctx.home.provider.todo_items(list_id)


@router.post("/todo/{list_id}/items", response_model=TodoItem, status_code=201)
async def add_todo(list_id: ListId, body: TodoCreate, user: AdminUser, ctx: Ctx) -> TodoItem:
    item = await ctx.home.provider.add_todo(list_id, body)
    logger.info("Todo added to %s by %s", list_id, user.username)
    return item


@router.patch("/todo/{list_id}/items/{item_id}", response_model=TodoItem)
async def update_todo(list_id: ListId, item_id: ItemId, body: TodoUpdate, _user: AdminUser, ctx: Ctx) -> TodoItem:
    return await ctx.home.provider.update_todo(list_id, item_id, body)


@router.delete("/todo/{list_id}/items/{item_id}", status_code=204)
async def delete_todo(list_id: ListId, item_id: ItemId, _user: AdminUser, ctx: Ctx) -> Response:
    await ctx.home.provider.delete_todo(list_id, item_id)
    return Response(status_code=204)


# -----------------------------------------------------------------------------
# Weather
# -----------------------------------------------------------------------------
@router.get("/weather", response_model=Weather)
async def weather(_user: CurrentUser, ctx: Ctx) -> Weather:
    """Home Assistant when configured, otherwise the free weather providers (demo data as fallback)."""
    if not ctx.settings.home_assistant_enabled and ctx.weather is not None:
        try:
            return await ctx.weather.home_weather()
        except ProviderError:
            logger.warning("Weather providers unavailable, falling back to demo weather")
    return await ctx.home.provider.weather()


# -----------------------------------------------------------------------------
# Plants (writes require admin)
# -----------------------------------------------------------------------------
@router.get("/plants", response_model=list[Plant])
async def plants(_user: CurrentUser, ctx: Ctx) -> list[Plant]:
    return await ctx.home.list_plants()


@router.post("/plants", response_model=Plant, status_code=201)
async def create_plant(body: PlantCreate, user: AdminUser, ctx: Ctx) -> Plant:
    return await ctx.home.create_plant(body, user.username)


@router.get("/plants/{plant_id}", response_model=Plant)
async def get_plant(plant_id: PlantId, _user: CurrentUser, ctx: Ctx) -> Plant:
    return await ctx.home.get_plant(plant_id)


@router.put("/plants/{plant_id}", response_model=Plant)
async def update_plant(plant_id: PlantId, body: PlantUpdate, _user: AdminUser, ctx: Ctx) -> Plant:
    return await ctx.home.update_plant(plant_id, body)


@router.delete("/plants/{plant_id}", status_code=204)
async def delete_plant(plant_id: PlantId, _user: AdminUser, ctx: Ctx) -> Response:
    await ctx.home.delete_plant(plant_id)
    return Response(status_code=204)


@router.post("/plants/{plant_id}/water", response_model=Plant)
async def water(plant_id: PlantId, user: AdminUser, ctx: Ctx) -> Plant:
    return await ctx.home.care(plant_id, "water", user.username)


@router.post("/plants/{plant_id}/fertilize", response_model=Plant)
async def fertilize(plant_id: PlantId, user: AdminUser, ctx: Ctx) -> Plant:
    return await ctx.home.care(plant_id, "fertilize", user.username)


@router.get("/plants/{plant_id}/history", response_model=list[CareAction])
async def history(plant_id: PlantId, _user: CurrentUser, ctx: Ctx) -> list[CareAction]:
    return await ctx.home.history(plant_id)

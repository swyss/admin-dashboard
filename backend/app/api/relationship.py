"""Relationship dashboard: everyone signed in reads, controllers and administrators edit."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path, Response
from starlette.concurrency import run_in_threadpool

from app.context import Ctx
from app.core.security import ControllerUser, CurrentUser
from app.models.relationship import (
    DateBase,
    Expense,
    ExpenseBase,
    Idea,
    IdeaBase,
    IdeaUpdate,
    ImportantDate,
    MoodCheckIn,
    MoodEntry,
    Note,
    NoteBase,
    NoteUpdate,
    Profile,
    RelationshipOverview,
)

router = APIRouter(prefix="/relationship", tags=["relationship"])
ItemId = Annotated[int, Path(ge=1, le=2**31)]


@router.get("", response_model=RelationshipOverview)
async def overview(_user: CurrentUser, ctx: Ctx) -> RelationshipOverview:
    return await run_in_threadpool(ctx.relationship.overview)


@router.put("/profile", response_model=Profile)
async def save_profile(body: Profile, _user: ControllerUser, ctx: Ctx) -> Profile:
    return await run_in_threadpool(ctx.relationship.save_profile, body)


# -- Dates ----------------------------------------------------------------------
@router.post("/dates", response_model=ImportantDate, status_code=201)
async def create_date(body: DateBase, _user: ControllerUser, ctx: Ctx) -> ImportantDate:
    return await run_in_threadpool(ctx.relationship.create_date, body)


@router.put("/dates/{item_id}", response_model=ImportantDate)
async def update_date(item_id: ItemId, body: DateBase, _user: ControllerUser, ctx: Ctx) -> ImportantDate:
    return await run_in_threadpool(ctx.relationship.update_date, item_id, body)


@router.delete("/dates/{item_id}", status_code=204)
async def delete_date(item_id: ItemId, _user: ControllerUser, ctx: Ctx) -> Response:
    await run_in_threadpool(ctx.relationship.delete_date, item_id)
    return Response(status_code=204)


# -- Notes ----------------------------------------------------------------------
@router.post("/notes", response_model=Note, status_code=201)
async def create_note(body: NoteBase, user: ControllerUser, ctx: Ctx) -> Note:
    return await run_in_threadpool(ctx.relationship.create_note, body, user.display_name)


@router.patch("/notes/{item_id}", response_model=Note)
async def update_note(item_id: ItemId, body: NoteUpdate, _user: ControllerUser, ctx: Ctx) -> Note:
    return await run_in_threadpool(ctx.relationship.update_note, item_id, body)


@router.delete("/notes/{item_id}", status_code=204)
async def delete_note(item_id: ItemId, _user: ControllerUser, ctx: Ctx) -> Response:
    await run_in_threadpool(ctx.relationship.delete_note, item_id)
    return Response(status_code=204)


# -- Ideas ----------------------------------------------------------------------
@router.post("/ideas", response_model=Idea, status_code=201)
async def create_idea(body: IdeaBase, user: ControllerUser, ctx: Ctx) -> Idea:
    return await run_in_threadpool(ctx.relationship.create_idea, body, user.display_name)


@router.patch("/ideas/{item_id}", response_model=Idea)
async def update_idea(item_id: ItemId, body: IdeaUpdate, _user: ControllerUser, ctx: Ctx) -> Idea:
    return await run_in_threadpool(ctx.relationship.update_idea, item_id, body)


@router.delete("/ideas/{item_id}", status_code=204)
async def delete_idea(item_id: ItemId, _user: ControllerUser, ctx: Ctx) -> Response:
    await run_in_threadpool(ctx.relationship.delete_idea, item_id)
    return Response(status_code=204)


# -- Expenses -------------------------------------------------------------------
@router.post("/expenses", response_model=Expense, status_code=201)
async def create_expense(body: ExpenseBase, _user: ControllerUser, ctx: Ctx) -> Expense:
    return await run_in_threadpool(ctx.relationship.create_expense, body)


@router.delete("/expenses/{item_id}", status_code=204)
async def delete_expense(item_id: ItemId, _user: ControllerUser, ctx: Ctx) -> Response:
    await run_in_threadpool(ctx.relationship.delete_expense, item_id)
    return Response(status_code=204)


@router.post("/expenses/settle", status_code=204)
async def settle(_user: ControllerUser, ctx: Ctx) -> Response:
    await run_in_threadpool(ctx.relationship.settle_all)
    return Response(status_code=204)


# -- Moods ----------------------------------------------------------------------
@router.put("/moods", response_model=MoodEntry)
async def check_in(body: MoodCheckIn, _user: ControllerUser, ctx: Ctx) -> MoodEntry:
    return await run_in_threadpool(ctx.relationship.check_in, body)

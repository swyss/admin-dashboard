"""Task lists app (git repository `tasks`)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path, Response
from starlette.concurrency import run_in_threadpool

from app.api.deps import author
from app.context import Ctx
from app.core.security import ControllerUser, CurrentUser
from app.models.repos import TaskCreate, TaskList, TaskListCreate, TaskListUpdate, TaskReorder, TaskUpdate
from app.services.tasks import TasksService

router = APIRouter(prefix="/tasks", tags=["tasks"])
Slug = Annotated[str, Path(pattern=r"^[a-z0-9-]{1,60}$")]
ItemId = Annotated[str, Path(pattern=r"^[a-z0-9]{4,16}$")]


def service(ctx: Ctx) -> TasksService:
    return TasksService(ctx.repos.get("tasks"))


@router.get("", response_model=list[TaskList])
async def lists(_user: CurrentUser, ctx: Ctx) -> list[TaskList]:
    return await run_in_threadpool(service(ctx).all)


@router.post("", response_model=TaskList, status_code=201)
async def create_list(body: TaskListCreate, user: ControllerUser, ctx: Ctx) -> TaskList:
    return await run_in_threadpool(service(ctx).create_list, body, author(user))


@router.patch("/{slug}", response_model=TaskList)
async def update_list(slug: Slug, body: TaskListUpdate, user: ControllerUser, ctx: Ctx) -> TaskList:
    return await run_in_threadpool(service(ctx).update_list, slug, body, author(user))


@router.delete("/{slug}", status_code=204)
async def delete_list(slug: Slug, user: ControllerUser, ctx: Ctx) -> Response:
    await run_in_threadpool(service(ctx).delete_list, slug, author(user))
    return Response(status_code=204)


@router.post("/{slug}/items", response_model=TaskList, status_code=201)
async def add_item(slug: Slug, body: TaskCreate, user: ControllerUser, ctx: Ctx) -> TaskList:
    return await run_in_threadpool(service(ctx).add, slug, body, author(user))


@router.patch("/{slug}/items/{item_id}", response_model=TaskList)
async def update_item(slug: Slug, item_id: ItemId, body: TaskUpdate, user: ControllerUser, ctx: Ctx) -> TaskList:
    return await run_in_threadpool(service(ctx).update, slug, item_id, body, author(user))


@router.delete("/{slug}/items/{item_id}", response_model=TaskList)
async def delete_item(slug: Slug, item_id: ItemId, user: ControllerUser, ctx: Ctx) -> TaskList:
    return await run_in_threadpool(service(ctx).remove, slug, item_id, author(user))


@router.post("/{slug}/clear-done", response_model=TaskList)
async def clear_done(slug: Slug, user: ControllerUser, ctx: Ctx) -> TaskList:
    return await run_in_threadpool(service(ctx).clear_done, slug, author(user))


@router.put("/{slug}/order", response_model=TaskList)
async def reorder(slug: Slug, body: TaskReorder, user: ControllerUser, ctx: Ctx) -> TaskList:
    return await run_in_threadpool(service(ctx).reorder, slug, body, author(user))

"""Notes app (git repository `notes`)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query, Response
from starlette.concurrency import run_in_threadpool

from app.api.deps import author
from app.context import Ctx
from app.core.security import ControllerUser, CurrentUser
from app.models.repos import Commit, NoteCreate, NoteFile, NoteMeta, NoteMove, NoteSave, NoteVersion
from app.services.notes import NotesService

router = APIRouter(prefix="/notes", tags=["notes"])
NotePath = Annotated[str, Query(min_length=4, max_length=255)]


def service(ctx: Ctx) -> NotesService:
    return NotesService(ctx.repos.get("notes"))


@router.get("", response_model=list[NoteMeta])
async def list_notes(
    _user: CurrentUser,
    ctx: Ctx,
    q: Annotated[str, Query(max_length=100)] = "",
    tag: Annotated[str | None, Query(max_length=40)] = None,
    folder: Annotated[str | None, Query(max_length=200)] = None,
) -> list[NoteMeta]:
    return await run_in_threadpool(service(ctx).search, q, tag, folder)


@router.get("/folders", response_model=list[str])
async def folders(_user: CurrentUser, ctx: Ctx) -> list[str]:
    return await run_in_threadpool(service(ctx).folders)


@router.get("/tags", response_model=dict[str, int])
async def tags(_user: CurrentUser, ctx: Ctx) -> dict[str, int]:
    return await run_in_threadpool(service(ctx).tags)


@router.get("/file", response_model=NoteFile)
async def get_note(path: NotePath, _user: CurrentUser, ctx: Ctx) -> NoteFile:
    return await run_in_threadpool(service(ctx).get, path)


@router.post("", response_model=NoteFile, status_code=201)
async def create_note(body: NoteCreate, user: ControllerUser, ctx: Ctx) -> NoteFile:
    return await run_in_threadpool(service(ctx).create, body, author(user))


@router.put("/file", response_model=NoteFile)
async def save_note(body: NoteSave, user: ControllerUser, ctx: Ctx) -> NoteFile:
    return await run_in_threadpool(service(ctx).save, body, author(user))


@router.post("/move", response_model=NoteFile)
async def move_note(body: NoteMove, user: ControllerUser, ctx: Ctx) -> NoteFile:
    return await run_in_threadpool(service(ctx).move, body, author(user))


@router.delete("/file", status_code=204)
async def delete_note(path: NotePath, user: ControllerUser, ctx: Ctx) -> Response:
    await run_in_threadpool(service(ctx).delete, path, author(user))
    return Response(status_code=204)


@router.get("/history", response_model=list[Commit])
async def history(path: NotePath, _user: CurrentUser, ctx: Ctx) -> list[Commit]:
    return await run_in_threadpool(service(ctx).history, path)


@router.get("/version", response_model=NoteVersion)
async def version(
    path: NotePath, _user: CurrentUser, ctx: Ctx, commit: Annotated[str, Query(pattern=r"^[0-9a-f]{7,40}$")]
) -> NoteVersion:
    return await run_in_threadpool(service(ctx).version, path, commit)

"""Ledger app (git repository `ledger`)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path, Query, Response
from starlette.concurrency import run_in_threadpool

from app.api.deps import author
from app.context import Ctx
from app.core.security import ControllerUser, CurrentUser
from app.models.repos import MONTH, LedgerEntry, LedgerEntryInput, LedgerMonth, LedgerYear
from app.services.ledger import LedgerService

router = APIRouter(prefix="/ledger", tags=["ledger"])
Month = Annotated[str, Query(pattern=MONTH)]
EntryId = Annotated[str, Path(pattern=r"^[a-z0-9]{4,16}$")]


def service(ctx: Ctx) -> LedgerService:
    return LedgerService(ctx.repos.get("ledger"), ctx.settings.ledger_currency)


@router.get("/months", response_model=list[str])
async def months(_user: CurrentUser, ctx: Ctx) -> list[str]:
    return await run_in_threadpool(service(ctx).months)


@router.get("", response_model=LedgerMonth)
async def month(month: Month, _user: CurrentUser, ctx: Ctx) -> LedgerMonth:
    return await run_in_threadpool(service(ctx).month, month)


@router.get("/year", response_model=LedgerYear)
async def year(_user: CurrentUser, ctx: Ctx, year: Annotated[int, Query(ge=1970, le=2200)]) -> LedgerYear:
    return await run_in_threadpool(service(ctx).year, year)


@router.post("/entries", response_model=LedgerEntry, status_code=201)
async def add(body: LedgerEntryInput, user: ControllerUser, ctx: Ctx) -> LedgerEntry:
    return await run_in_threadpool(service(ctx).add, body, author(user))


@router.put("/entries/{entry_id}", response_model=LedgerEntry)
async def update(
    entry_id: EntryId, month: Month, body: LedgerEntryInput, user: ControllerUser, ctx: Ctx
) -> LedgerEntry:
    return await run_in_threadpool(service(ctx).update, month, entry_id, body, author(user))


@router.delete("/entries/{entry_id}", status_code=204)
async def delete(entry_id: EntryId, month: Month, user: ControllerUser, ctx: Ctx) -> Response:
    await run_in_threadpool(service(ctx).delete, month, entry_id, author(user))
    return Response(status_code=204)

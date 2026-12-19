from collections.abc import Callable
from typing import Annotated, Protocol
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse

from citizenpath.api.errors import failure
from citizenpath.content import Locale, Value
from citizenpath.infrastructure.unit_of_work import UnitOfWork
from citizenpath.modules.authentication.public import Actor
from citizenpath.modules.examinations.service import Exams, Refused


class Scope(Protocol):
    tx: UnitOfWork
    exams: Exams


class Start(Value):
    locale: Locale


class Answer(Value):
    revision: UUID
    choice: UUID


async def refused(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, Refused)
    return failure(request, exc.status, exc.code, "Examination request declined.")


def router(
    scope: Callable[..., object], authenticate: Callable[..., object], limit: Callable[..., object]
) -> APIRouter:
    routes = APIRouter(prefix="/attempts", dependencies=[Depends(limit)])

    @routes.get("")
    async def overview(
        actor: Annotated[Actor, Depends(authenticate)],
        s: Annotated[Scope, Depends(scope)],
        offset: Annotated[int, Query(ge=0, le=1000000)] = 0,
    ) -> dict[str, object]:
        return await s.exams.overview(actor.profile.id, offset)

    @routes.post("", status_code=201)
    async def start(
        body: Start,
        response: Response,
        actor: Annotated[Actor, Depends(authenticate)],
        s: Annotated[Scope, Depends(scope)],
        idempotency_key: Annotated[UUID, Header()],
    ) -> dict[str, object]:
        a, new = await s.exams.start(actor.profile.id, idempotency_key, body.locale)
        data = await s.exams.view(a)
        await s.tx.commit()
        response.status_code = 201 if new else 200
        response.headers["Location"] = f"/api/v1/attempts/{a.id}"
        response.headers["ETag"] = f'"{a.version}"'
        return data

    @routes.get("/{aid}")
    async def resume(
        aid: UUID,
        response: Response,
        actor: Annotated[Actor, Depends(authenticate)],
        s: Annotated[Scope, Depends(scope)],
    ) -> dict[str, object]:
        a = await s.exams.owned(actor.profile.id, aid)
        response.headers["ETag"] = f'"{a.version}"'
        return await s.exams.view(a)

    @routes.put("/{aid}/answers/{position}")
    async def save(
        aid: UUID,
        position: int,
        body: Answer,
        response: Response,
        actor: Annotated[Actor, Depends(authenticate)],
        s: Annotated[Scope, Depends(scope)],
        if_match: Annotated[str | None, Header()] = None,
    ) -> dict[str, int]:
        if if_match is None:
            raise HTTPException(428)
        a = await s.exams.owned(actor.profile.id, aid)
        await s.exams.answer(a, position, body.revision, body.choice, if_match)
        await s.tx.commit()
        response.headers["ETag"] = f'"{a.version}"'
        return {"version": a.version}

    @routes.post("/{aid}/submit")
    async def submit(
        aid: UUID,
        response: Response,
        actor: Annotated[Actor, Depends(authenticate)],
        s: Annotated[Scope, Depends(scope)],
        if_match: Annotated[str | None, Header()] = None,
        timeout_only: bool = False,
    ) -> dict[str, object]:
        a = await s.exams.owned(actor.profile.id, aid)
        if (
            not timeout_only
            and a.state == "IN_PROGRESS"
            and if_match is not None
            and if_match != f'"{a.version}"'
        ):
            raise Refused("stale_version", 412)
        await s.exams.finalize(a, timeout_only=timeout_only)
        data = await s.exams.view(a)
        await s.tx.commit()
        response.headers["ETag"] = f'"{a.version}"'
        return data

    return routes

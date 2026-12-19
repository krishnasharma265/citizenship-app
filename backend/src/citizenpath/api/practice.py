from collections.abc import Awaitable, Callable
from typing import Annotated, Protocol, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from citizenpath.api.errors import failure
from citizenpath.content import Value
from citizenpath.infrastructure.unit_of_work import UnitOfWork
from citizenpath.modules.authentication.public import Actor
from citizenpath.modules.questions.practice import Declined, Practice
from citizenpath.modules.questions.public import Selection


class Scope(Protocol):
    practice: Practice
    tx: UnitOfWork


class Answer(Value):
    session_id: UUID
    revision: UUID
    choice: UUID


async def declined(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, Declined)
    return failure(request, exc.status, exc.code, "Practice request declined.")


def router(
    scope: Callable[..., object],
    require: Callable[..., Callable[..., object]],
    limit: Callable[..., Awaitable[None]],
) -> APIRouter:
    authenticate = cast(Callable[..., Awaitable[Actor]], require("self:read"))

    async def throttle(request: Request) -> None:
        await limit(request)

    routes = APIRouter(dependencies=[Depends(throttle)])

    async def owner(request: Request, s: Annotated[Scope, Depends(scope)]) -> UUID | None:
        if "authorization" not in request.headers:
            return None
        if "x-practice-token" in request.headers:
            raise HTTPException(400)
        return (await authenticate(request, s)).profile.id

    @routes.post("/practice/sessions", status_code=201)
    async def start(
        body: Selection,
        s: Annotated[Scope, Depends(scope)],
        uid: Annotated[UUID | None, Depends(owner)],
    ) -> dict[str, object]:
        result = await s.practice.start(uid, body)
        await s.tx.commit()
        return result

    @routes.get("/practice/sessions/{sid}")
    async def resume(
        sid: UUID,
        s: Annotated[Scope, Depends(scope)],
        uid: Annotated[UUID | None, Depends(owner)],
        x_practice_token: Annotated[str | None, Header(max_length=64)] = None,
    ) -> dict[str, object]:
        row = await s.practice.owned(sid, uid, x_practice_token)
        return await s.practice.resume(row)

    @routes.post("/practice/answers")
    async def submit(
        body: Answer,
        s: Annotated[Scope, Depends(scope)],
        uid: Annotated[UUID | None, Depends(owner)],
        idempotency_key: Annotated[UUID, Header()],
        x_practice_token: Annotated[str | None, Header(max_length=64)] = None,
    ) -> dict[str, object]:
        row = await s.practice.owned(body.session_id, uid, x_practice_token)
        result = await s.practice.answer(
            row, body.revision, body.choice, idempotency_key, x_practice_token
        )
        await s.tx.commit()
        return result

    @routes.get("/me/practice")
    async def history(
        actor: Annotated[Actor, Depends(authenticate)],
        s: Annotated[Scope, Depends(scope)],
        offset: Annotated[int, Query(ge=0, le=1000000)] = 0,
    ) -> list[dict[str, object]]:
        return await s.practice.history(actor.profile.id, offset)

    return routes

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated, Any, Literal, Protocol
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from citizenpath.api.errors import failure
from citizenpath.content import Document, Key, Kind, Locale, Ref
from citizenpath.infrastructure.unit_of_work import UnitOfWork
from citizenpath.modules.administration.persistence import Catalog, expired
from citizenpath.modules.administration.public import Bundle, Decision, Problem
from citizenpath.modules.authentication.public import Actor
from citizenpath.modules.citizenship_guidance.public import Guide
from citizenpath.modules.learning.public import Chapter, Concept, Lesson, Topic
from citizenpath.modules.legal_content.public import Source


class EditorialScope(Protocol):
    tx: UnitOfWork
    catalog: Catalog


async def problem_handler(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, Problem):
        raise TypeError("unexpected error registration")
    message = "Content operation declined."
    if exc.key:
        message += f" Item: {exc.key}."
    return failure(request, exc.status, exc.code, message)


def localize(doc: Document, locale: Locale) -> dict[str, object]:
    if isinstance(doc, Source):
        return doc.reference(locale)
    if not isinstance(doc, Chapter | Topic | Concept | Lesson | Guide):
        raise Problem("not_found", status=404)
    view: dict[str, object] = {
        "key": doc.key,
        "revision": doc.revision,
        "title": doc.title.read(locale),
        "position": doc.position,
        "sources": doc.sources,
        "verified_on": doc.verified_on,
        "review_due": doc.review_due,
    }
    if isinstance(doc, Topic):
        view["chapter"] = doc.chapter
    if isinstance(doc, Concept | Lesson):
        view["topic"] = doc.topic
    if isinstance(doc, Concept):
        view["prerequisites"] = doc.prerequisites
    if isinstance(doc, Lesson):
        view.update(body=doc.body.read(locale), concepts=doc.concepts)
    if isinstance(doc, Guide):
        view.update(
            disclaimer=doc.disclaimer.read(locale),
            steps=[
                {
                    "instruction": s.instruction.read(locale),
                    "checklist": [v.read(locale) for v in s.checklist],
                    "handoff": s.handoff,
                }
                for s in doc.steps
            ],
        )
    return view


def router(scope: Callable[..., Any], require: Callable[..., Any]) -> APIRouter:
    routes = APIRouter()

    @routes.post("/admin/content/import")
    async def ingest(
        bundle: Bundle,
        s: Annotated[EditorialScope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("content:write"))],
        dry_run: bool = False,
    ) -> dict[str, object]:
        report = await s.catalog.ingest(actor, bundle)
        if not dry_run:
            await s.tx.commit()
        return {"dry_run": dry_run, "items": report}

    @routes.get("/admin/content/{identity}")
    async def review(
        identity: UUID,
        s: Annotated[EditorialScope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("self:read", frozenset({"editor", "reviewer"})))],
    ) -> dict[str, object]:
        row, doc = await s.catalog.review(actor, identity)
        return {
            "document": doc.model_dump(mode="json"),
            "version": row.version,
            "state": "expired"
            if row.state == "published" and expired(row, datetime.now(UTC).date())
            else row.state,
            "author": row.author,
            "reviewer": row.reviewer,
        }

    @routes.post("/admin/content/{identity}/actions")
    async def act(
        identity: UUID,
        decision: Decision,
        s: Annotated[EditorialScope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("self:read", frozenset({"editor", "reviewer"})))],
    ) -> dict[str, object]:
        state = await s.catalog.decide(actor, identity, decision)
        await s.tx.commit()
        return {"state": state, "version": decision.version + 1}

    @routes.get("/admin/audit")
    async def audit(
        s: Annotated[EditorialScope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("audit:read"))],
        after: Annotated[int, Query(ge=0)] = 0,
    ) -> list[dict[str, object]]:
        return await s.catalog.audit(actor, after)

    @routes.get("/practice/items")
    async def practice(
        s: Annotated[EditorialScope, Depends(scope)],
        locale: Locale = "en",
        limit: Annotated[int, Query(ge=1, le=50)] = 10,
        concept: Key | None = None,
    ) -> list[dict[str, object]]:
        return await s.catalog.select_questions("practice", locale, limit, concept)

    @routes.get("/references/{key}")
    async def reference(
        key: Key,
        revision: Annotated[int, Query(ge=1, le=2147483647)],
        s: Annotated[EditorialScope, Depends(scope)],
        locale: Locale = "en",
    ) -> dict[str, object]:
        result = await s.catalog.resolve(Ref(key=key, revision=revision), locale)
        if not result:
            raise HTTPException(404)
        return result

    @routes.get("/learning/{kind}")
    async def hierarchy(
        kind: Literal["chapter", "topic", "concept"],
        s: Annotated[EditorialScope, Depends(scope)],
        locale: Locale = "en",
        parent: Key | None = None,
        offset: Annotated[int, Query(ge=0)] = 0,
    ) -> list[dict[str, object]]:
        return [
            localize(d, locale) for d in await s.catalog.browse(kind, related=parent, offset=offset)
        ]

    def collection(path: str, kind: Kind) -> None:
        async def listing(
            s: Annotated[EditorialScope, Depends(scope)],
            locale: Locale = "en",
            related: Key | None = None,
            offset: Annotated[int, Query(ge=0)] = 0,
        ) -> list[dict[str, object]]:
            return [
                localize(d, locale)
                for d in await s.catalog.browse(kind, related=related, offset=offset)
            ]

        async def detail(
            key: Key, s: Annotated[EditorialScope, Depends(scope)], locale: Locale = "en"
        ) -> dict[str, object]:
            rows = await s.catalog.browse(kind, key=key)
            if not rows:
                raise HTTPException(404)
            view = localize(rows[0], locale)
            if isinstance(rows[0], Lesson):
                view["revision_id"] = await s.catalog.lesson_id(rows[0])
            return view

        routes.add_api_route(path, listing, methods=["GET"], name=f"list_{kind}")
        routes.add_api_route(path + "/{key}", detail, methods=["GET"], name=f"get_{kind}")

    collection("/lessons", "lesson")
    collection("/guidance", "guide")
    return routes

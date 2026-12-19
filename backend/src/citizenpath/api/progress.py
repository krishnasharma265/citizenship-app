"""Compose owner-scoped evidence, curriculum metadata and safe question presentation."""

from collections.abc import Callable
from dataclasses import asdict
from datetime import date, datetime, timedelta
from typing import Annotated, Protocol
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from citizenpath.content import Locale
from citizenpath.infrastructure.unit_of_work import UnitOfWork
from citizenpath.modules.administration.persistence import Catalog
from citizenpath.modules.authentication.public import Actor
from citizenpath.modules.examinations.models import Attempts
from citizenpath.modules.learning.completion import Completions
from citizenpath.modules.progress.analytics import Policy, Report, Row, Window
from citizenpath.modules.progress.models import Observations
from citizenpath.modules.questions.missed import Missed


class Scope(Protocol):
    tx: UnitOfWork
    catalog: Catalog
    observations: Observations
    attempts: Attempts
    completions: Completions
    missed: Missed


class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    timezone: str = Field(default="UTC", max_length=80, pattern=r"^[a-zA-Z0-9_+/-]+$")
    start: date | None = None
    end: date | None = None
    offset: int = Field(default=0, ge=0, le=1000000)
    limit: int = Field(default=25, ge=1, le=100)
    locale: Locale = "en"

    def window(self) -> Window:
        try:
            zone = ZoneInfo(self.timezone)
        except ZoneInfoNotFoundError, ValueError:
            raise HTTPException(422) from None
        today = datetime.now(zone).date()
        end = self.end or today
        if not date(2000, 1, 1) <= end <= today:
            raise HTTPException(422)
        start = self.start or end - timedelta(days=89)
        if not 0 <= (end - start).days < 366:
            raise HTTPException(422)
        return Window(zone, start, end)


def router(
    scope: Callable[..., object],
    authenticate: Callable[..., object],
    limit: Callable[..., object],
    policy: Policy,
) -> APIRouter:
    routes = APIRouter(prefix="/me", dependencies=[Depends(limit)])

    @routes.put("/completions/{revision}", status_code=204)
    async def complete(
        revision: UUID,
        actor: Annotated[Actor, Depends(authenticate)],
        s: Annotated[Scope, Depends(scope)],
    ) -> None:
        if not await s.completions.complete(actor.profile.id, revision):
            raise HTTPException(404)
        await s.tx.commit()

    def endpoint(metric: str) -> None:
        async def report(
            actor: Annotated[Actor, Depends(authenticate)],
            s: Annotated[Scope, Depends(scope)],
            filters: Annotated[Filters, Query()],
        ) -> Row:
            window = filters.window()
            uid = actor.profile.id
            start, end = window.bounds()
            result: Row = dict(start=window.first, end=window.last, timezone=window.zone.key)
            offset, size = filters.offset, filters.limit
            if metric == "missed":
                ids = await s.observations.missed(uid, start, end)
                prompts = await s.missed.resolve(ids, filters.locale, offset, size + 1)
                return dict(
                    result,
                    items=prompts[:size],
                    next_offset=offset + size if len(prompts) > size else None,
                )
            result["thresholds"] = asdict(policy)
            outcomes = (
                await s.attempts.outcomes(uid, start, end)
                if metric in ("overall", "readiness", "examinations")
                else []
            )
            if metric == "examinations":
                rows: list[Row] = [asdict(o) for o in reversed(outcomes)]
            else:
                events = await s.observations.history(uid, start, end)
                data = Report(events, outcomes, window, policy)
                if metric == "streaks":
                    return result | data.streaks()
                if metric in ("activity", "trends"):
                    rows = data.calendar(weekly=metric == "trends")
                else:
                    tree = await s.catalog.curriculum({c for e in events for c in e.concepts})
                    if metric == "overall":
                        return result | data.overall(tree)
                    if metric == "readiness":
                        return result | data.readiness(tree)
                    if metric == "weak-areas":
                        rows = data.weak_areas(tree)
                    else:
                        rows = data.areas(tree, metric)
            return dict(
                result,
                items=rows[offset : offset + size],
                total=len(rows),
                next_offset=offset + size if len(rows) > offset + size else None,
            )

        path = "/missed" if metric == "missed" else "/progress"
        if metric not in ("missed", "overall"):
            path += "/" + metric
        routes.add_api_route(path, report, methods=["GET"], name=f"progress_{metric}")

    for name in (
        "overall",
        "chapters",
        "topics",
        "concepts",
        "weak-areas",
        "activity",
        "trends",
        "streaks",
        "readiness",
        "examinations",
        "missed",
    ):
        endpoint(name)
    return routes

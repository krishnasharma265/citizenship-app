from collections.abc import Callable
from datetime import UTC, date, datetime
from typing import Annotated, Any, Literal, Protocol
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict

from citizenpath.infrastructure.reporting import dashboard
from citizenpath.infrastructure.staff import accounts, fresh, manage
from citizenpath.infrastructure.unit_of_work import UnitOfWork
from citizenpath.modules.administration.management import (
    Command,
    Data,
    Export,
    Filters,
    Reason,
    Role,
    csv_text,
    events,
    record,
)
from citizenpath.modules.administration.persistence import Catalog
from citizenpath.modules.authentication.public import Actor
from citizenpath.modules.authentication.service import Auth


class Scope(Protocol):
    tx: UnitOfWork
    catalog: Catalog
    auth: Auth


class Report(BaseModel):
    model_config = ConfigDict(extra="forbid")
    days: Literal[7, 30, 90]
    reason: Reason


def router(scope: Callable[..., Any], require: Callable[..., Any]) -> APIRouter:
    routes = APIRouter(prefix="/admin")

    @routes.get("/users")
    async def users(
        s: Annotated[Scope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("accounts:manage"))],
        search: Annotated[str, Query(pattern="^[A-Fa-f0-9-]{0,36}$")] = "",
        status: Literal["pending", "active", "suspended", "closing"] | None = None,
        role: Role | None = None,
        verified: bool | None = None,
        offset: Annotated[int, Query(ge=0, le=2147483647)] = 0,
    ) -> Data:
        return await accounts(s.tx.session, actor, search, status, role, verified, offset)

    @routes.get("/users/{uid}")
    async def detail(
        uid: UUID,
        s: Annotated[Scope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("accounts:manage"))],
    ) -> Data:
        return await accounts(s.tx.session, actor, "", None, None, None, 0, uid)

    @routes.post("/users/{uid}")
    async def change(
        uid: UUID,
        body: Command,
        request: Request,
        s: Annotated[Scope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("accounts:manage"))],
    ) -> Data:
        data = await manage(s.tx.session, s.auth, actor, uid, body, UUID(request.state.request_id))
        await s.tx.commit()
        return data

    @routes.get("/analytics")
    async def analytics(
        request: Request,
        s: Annotated[Scope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("analytics:read"))],
        days: Literal["7", "30", "90"] = "30",
    ) -> Data:
        data = await dashboard(s.catalog, int(days), datetime.now(UTC))
        return dict(
            data,
            backend="responding",
            database="ready" if await request.app.state.check_database() else "unavailable",
            worker=None,
        )

    @routes.get("/events")
    async def audit(
        s: Annotated[Scope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("audit:read"))],
        start: date,
        end: date,
        action: Annotated[str | None, Query(pattern="^[a-z_]{1,64}$")] = None,
        outcome: Annotated[str | None, Query(pattern="^[a-z_]{1,64}$")] = None,
        resource: Annotated[str | None, Query(pattern="^[a-zA-Z0-9_:/.-]{1,120}$")] = None,
        actor_id: UUID | None = None,
        request_id: UUID | None = None,
        offset: Annotated[int, Query(ge=0, le=2147483647)] = 0,
    ) -> Data:
        return await events(
            s.tx.session,
            Filters(
                start=start,
                end=end,
                actor=actor_id,
                request_id=request_id,
                action=action,
                outcome=outcome,
                resource=resource,
            ),
            offset,
            25,
        )

    @routes.post("/events/export")
    async def audit_export(
        body: Export,
        request: Request,
        s: Annotated[Scope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("audit:read"))],
    ) -> Data:
        await fresh(s.tx.session, actor)
        page = await events(s.tx.session, body.filters, 0, 500)
        rows = page["items"]
        csv = csv_text(
            rows,
            ["at", "event", "actor", "action", "resource", "previous", "outcome", "request_id"],
        )
        record(
            s.tx.session,
            actor,
            UUID(request.state.request_id),
            "export",
            "audit",
            body.reason,
            "completed",
            str(len(rows)),
        )
        await s.tx.commit()
        return dict(csv=csv, rows=len(rows), more=page["more"])

    @routes.post("/analytics/export")
    async def analytics_export(
        body: Report,
        request: Request,
        s: Annotated[Scope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("analytics:read"))],
    ) -> Data:
        await fresh(s.tx.session, actor)
        data = await dashboard(s.catalog, body.days, datetime.now(UTC))
        rows = [
            dict(as_of=data["as_of"], days=body.days, section=key, metric=k, value=v)
            for key in ("metrics", "inventory", "backlog", "imports")
            for k, v in data[key].items()
        ]
        csv = csv_text(rows, ["as_of", "days", "section", "metric", "value"])
        record(
            s.tx.session,
            actor,
            UUID(request.state.request_id),
            "export",
            "analytics",
            body.reason,
            "completed",
            str(len(rows)),
        )
        await s.tx.commit()
        return dict(csv=csv, rows=len(rows), more=False)

    return routes

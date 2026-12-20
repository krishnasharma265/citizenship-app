"""Least-privilege staff commands and minimized audit projections."""

import csv
from datetime import UTC, date, datetime, time, timedelta
from io import StringIO
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import Field
from sqlalchemy import String, cast, literal, select, union_all
from sqlalchemy.ext.asyncio import AsyncSession

from citizenpath.content import Value
from citizenpath.modules.authentication.public import Actor

from .models import Audit, ImportEvent, Release, StaffEvent
from .public import Problem

type Data = dict[str, Any]
type Role = Literal["learner", "editor", "reviewer", "auditor", "administrator"]
type Reason = Literal[
    "security_incident",
    "policy_violation",
    "access_review",
    "account_recovery",
    "staff_reassignment",
    "compliance_review",
]


class Command(Value):
    action: Literal["suspend", "reactivate", "revoke", "role"]
    reason: Reason
    version: int = Field(gt=0, strict=True)
    role: Literal["editor", "reviewer", "auditor"] | None = None
    session: UUID | None = None


class Filters(Value):
    start: date
    end: date
    actor: UUID | None = None
    request_id: UUID | None = None
    action: str | None = Field(default=None, max_length=64, pattern=r"^[a-z_]+$")
    resource: str | None = Field(default=None, max_length=120, pattern=r"^[a-zA-Z0-9_:/.-]+$")
    outcome: str | None = Field(default=None, max_length=64, pattern=r"^[a-z_]+$")


class Export(Value):
    reason: Reason
    filters: Filters


def record(
    db: AsyncSession,
    actor: Actor,
    request: UUID,
    action: str,
    resource: str,
    reason: str,
    outcome: str,
    previous: str = "",
) -> None:
    db.add(
        StaffEvent(
            id=uuid4(),
            actor=actor.profile.id,
            request_id=request,
            at=datetime.now(UTC),
            action=action,
            resource=resource,
            reason=reason,
            outcome=outcome,
            previous=previous,
        )
    )


async def events(db: AsyncSession, filters: Filters, offset: int, limit: int) -> Data:
    if (
        filters.end < filters.start
        or filters.end > datetime.now(UTC).date()
        or (filters.end - filters.start).days >= 90
        or filters.start.year < 2000
    ):
        raise Problem("invalid_window", status=422)
    start = datetime.combine(filters.start, time.min, UTC)
    end = datetime.combine(filters.end, time.min, UTC) + timedelta(days=1)
    # Never project free-text editorial notes, account fields or uploaded documents.
    stream = union_all(
        select(
            StaffEvent.at,
            StaffEvent.actor,
            StaffEvent.request_id,
            StaffEvent.action,
            StaffEvent.resource,
            StaffEvent.outcome,
            StaffEvent.previous,
            StaffEvent.reason,
            cast(StaffEvent.id, String).label("event"),
        ),
        select(
            Audit.at,
            Audit.actor,
            Audit.request_id,
            Audit.action,
            Release.key + literal(":") + cast(Release.revision, String),
            Audit.outcome,
            Audit.previous_state,
            Audit.reason,
            literal("decision:") + cast(Audit.id, String),
        ).join(Release),
        select(
            ImportEvent.at,
            ImportEvent.actor,
            ImportEvent.request_id,
            literal("import"),
            cast(ImportEvent.import_id, String),
            ImportEvent.outcome,
            literal(""),
            ImportEvent.policy,
            literal("import:") + cast(ImportEvent.request_id, String),
        ),
    ).subquery()
    stmt = select(stream).where(stream.c.at >= start, stream.c.at < end)
    for k in ("actor", "request_id", "action", "outcome", "resource"):
        value = getattr(filters, k)
        if value is not None:
            stmt = stmt.where(stream.c[k] == value)
    rows = (
        (
            await db.execute(
                stmt.order_by(stream.c.at.desc(), stream.c.event.desc())
                .offset(offset)
                .limit(limit + 1)
            )
        )
        .mappings()
        .all()
    )
    return dict(items=[dict(r) for r in rows[:limit]], more=len(rows) > limit)


def csv_text(rows: list[Data], fields: list[str]) -> str:
    buffer = StringIO(newline="")
    writer = csv.writer(buffer, quoting=csv.QUOTE_ALL)

    def safe(value: object) -> str:
        s = "" if value is None else str(value)
        if s.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")) or s.startswith(
            ("\t", "\r", "\n")
        ):
            return "'" + s
        return s

    writer.writerow(fields)
    for row in rows:
        writer.writerow([safe(row[k]) for k in fields])
    return buffer.getvalue()

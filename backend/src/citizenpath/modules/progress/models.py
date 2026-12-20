from datetime import datetime
from typing import Literal, cast
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, select, text
from sqlalchemy.dialects.postgresql import JSONB, insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from citizenpath.content import Ref
from citizenpath.infrastructure.database import Base

from .public import Observation


class Evidence(Base):
    __tablename__ = "progress_observation"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    learner: Mapped[UUID] = mapped_column(ForeignKey("users_account.id", ondelete="CASCADE"))
    revision: Mapped[UUID]
    concepts: Mapped[list[dict[str, object]]] = mapped_column(JSONB)
    correct: Mapped[bool | None]
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    evidence: Mapped[str]
    __table_args__ = (
        CheckConstraint(
            "jsonb_array_length(concepts)>0 AND ((evidence IN ('practice','mock') "
            "AND correct IS NOT NULL) OR (evidence='lesson' AND correct IS NULL))",
            name="progress_observation_check",
        ),
        Index("ix_progress_time", "learner", "occurred_at", "id"),
        Index(
            "uq_lesson_completion",
            "learner",
            "revision",
            unique=True,
            postgresql_where=text("evidence='lesson'"),
        ),
        Index("ix_observation_history", "learner", "evidence", "occurred_at"),
    )


class Observations:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def record(self, event: Observation) -> None:
        await self.record_many((event,))

    async def record_many(self, events: tuple[Observation, ...]) -> None:
        if not events:
            return
        rows = []
        for event in sorted(events, key=lambda e: e.id):
            if event.occurred_at.utcoffset() is None:
                raise ValueError("Expected aware observation time")
            rows.append(
                dict(
                    id=event.id,
                    learner=event.learner,
                    revision=event.revision,
                    concepts=[c.model_dump() for c in event.concepts],
                    correct=event.correct,
                    occurred_at=event.occurred_at,
                    evidence=event.evidence,
                )
            )
        statement = insert(Evidence).values(rows).on_conflict_do_nothing().returning(Evidence.id)
        inserted = list(await self.db.scalars(statement))
        if len(inserted) == len(rows):
            return
        # Reconcile retries and conflicting payloads in one fresh statement after INSERT.
        stored = await self.db.scalars(
            select(Evidence).where(Evidence.id.in_([e.id for e in events]))
        )
        by_id = {r.id: r for r in stored}
        for values in rows:
            saved = by_id.get(cast(UUID, values["id"]))
            if values["evidence"] == "lesson":
                values.pop("occurred_at")
            if saved is None or any(getattr(saved, k) != v for k, v in values.items()):
                raise ValueError("Conflicting observation")

    async def history(self, uid: UUID, start: datetime, end: datetime) -> list[Observation]:
        rows = await self.db.scalars(
            select(Evidence)
            .where(
                Evidence.learner == uid, Evidence.occurred_at >= start, Evidence.occurred_at < end
            )
            .order_by(Evidence.occurred_at, Evidence.id)
        )
        return [
            Observation(
                row.id,
                uid,
                row.revision,
                tuple(Ref.model_validate(ref) for ref in row.concepts),
                row.correct,
                row.occurred_at,
                cast(Literal["practice", "mock", "lesson"], row.evidence),
            )
            for row in rows
        ]

    async def missed(self, uid: UUID, start: datetime, end: datetime) -> list[UUID]:
        return list(
            await self.db.scalars(
                select(Evidence.revision)
                .where(
                    Evidence.learner == uid,
                    Evidence.occurred_at >= start,
                    Evidence.occurred_at < end,
                    Evidence.evidence == "practice",
                    Evidence.correct.is_(False),
                )
                .distinct()
            )
        )


Index("ix_report_progress_observation", Evidence.occurred_at)

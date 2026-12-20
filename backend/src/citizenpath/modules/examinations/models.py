from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from citizenpath.content import Locale
from citizenpath.infrastructure.content import Snapshot
from citizenpath.infrastructure.database import Base
from citizenpath.modules.progress.public import Outcome
from citizenpath.modules.questions.public import MockItem

from .service import Attempt, Specification


class ExamRow(Base):
    __tablename__ = "examinations_attempt"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    learner: Mapped[UUID] = mapped_column(ForeignKey("users_account.id", ondelete="CASCADE"))
    key: Mapped[UUID]
    locale: Mapped[Locale] = mapped_column(String(2))
    spec: Mapped[dict[str, Any]] = mapped_column(JSONB)
    started: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    version: Mapped[int]
    state: Mapped[str]
    answers: Mapped[dict[str, str]] = mapped_column(JSONB)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    finalized: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        UniqueConstraint("learner", "key"),
        CheckConstraint("deadline > started AND version>0 AND locale IN ('en','fr')"),
        CheckConstraint(
            "(state='IN_PROGRESS' AND finalized IS NULL AND result IS NULL) OR "
            "(state='COMPLETED' AND finalized IS NOT NULL AND result IS NOT NULL) OR "
            "(state='INVALIDATED' AND finalized IS NOT NULL AND result IS NULL)"
        ),
        Index(
            "ix_exam_finalized", "learner", "finalized", postgresql_where=text("state='COMPLETED'")
        ),
        Index("ix_exam_due", "deadline", "id", postgresql_where=text("state='IN_PROGRESS'")),
    )


class Pin(Base):
    __tablename__ = "examinations_item"
    attempt: Mapped[UUID] = mapped_column(
        ForeignKey("examinations_attempt.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(primary_key=True)
    revision: Mapped[UUID] = mapped_column(ForeignKey("questions_question_revision.release_id"))
    identity: Mapped[str]
    options: Mapped[list[str]] = mapped_column(JSONB)
    __table_args__ = (
        UniqueConstraint("attempt", "revision"),
        UniqueConstraint("attempt", "identity"),
        CheckConstraint("position>0 AND jsonb_array_length(options)>=2"),
    )


class Attempts:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def now(self) -> datetime:
        stamp: datetime = (await self.db.execute(select(func.clock_timestamp()))).scalar_one()
        return stamp.astimezone(UTC)

    async def lock(
        self, learner: UUID, attempt: UUID | None = None, key: UUID | None = None
    ) -> Attempt | None:
        row = await self.db.scalar(
            select(ExamRow)
            .where(
                ExamRow.learner == learner, ExamRow.id == attempt if attempt else ExamRow.key == key
            )
            .with_for_update()
        )
        if not row:
            return None
        pins = await self.db.scalars(
            select(Pin).where(Pin.attempt == row.id).order_by(Pin.position)
        )
        items = tuple(
            MockItem(
                identity=p.identity, revision=p.revision, options=tuple(UUID(o) for o in p.options)
            )
            for p in pins
        )
        return Attempt(
            row.id,
            learner,
            row.key,
            row.locale,
            Specification.model_validate(row.spec),
            row.started,
            row.deadline,
            items,
            row.version,
            row.state,
            {UUID(k): UUID(v) for k, v in row.answers.items()},
            row.result,
            row.finalized,
        )

    async def write(self, a: Attempt, new: bool = False) -> None:
        if new:
            row = ExamRow(
                id=a.id,
                learner=a.learner,
                key=a.key,
                locale=a.locale,
                spec=a.spec.model_dump(mode="json"),
                started=a.started,
                deadline=a.deadline,
            )
            self.db.add(row)
        else:
            saved = await self.db.get(ExamRow, a.id)
            assert saved
            row = saved
        row.version = a.version
        row.state = a.state
        row.finalized = a.finalized
        row.answers = {str(k): str(v) for k, v in a.answers.items()}
        row.result = a.result
        await self.db.flush()
        if new:
            self.db.add_all(
                Pin(
                    attempt=a.id,
                    position=index,
                    revision=item.revision,
                    identity=item.identity,
                    options=[str(o) for o in item.options],
                )
                for index, item in enumerate(a.items, 1)
            )
            await self.db.flush()

    async def history(self, uid: UUID, offset: int, size: int) -> list[dict[str, object]]:
        # No pinned prompts, answers or submission keys in the history projection.
        rows = await self.db.execute(
            select(
                ExamRow.id,
                ExamRow.state,
                ExamRow.locale,
                ExamRow.started,
                ExamRow.deadline,
                ExamRow.finalized,
                ExamRow.result["percentage"],
                ExamRow.result["passed"],
            )
            .where(ExamRow.learner == uid)
            .order_by(
                (ExamRow.state == "IN_PROGRESS").desc(), ExamRow.started.desc(), ExamRow.id.desc()
            )
            .offset(offset)
            .limit(size)
        )
        return [
            dict(
                id=aid,
                state=state,
                locale=locale,
                started=start,
                deadline=end,
                finalized=finished,
                percentage=percentage,
                passed=passed,
            )
            for aid, state, locale, start, end, finished, percentage, passed in rows
        ]

    async def outcomes(self, uid: UUID, start: datetime, end: datetime) -> list[Outcome]:
        rows = await self.db.execute(
            select(
                ExamRow.id,
                ExamRow.spec["revision"],
                ExamRow.finalized,
                ExamRow.result["passed"],
                ExamRow.result["percentage"],
            )
            .where(
                ExamRow.learner == uid,
                ExamRow.state == "COMPLETED",
                ExamRow.finalized >= start,
                ExamRow.finalized < end,
            )
            .order_by(ExamRow.finalized, ExamRow.id)
        )
        return [Outcome(*row) for row in rows]


class ProposalRevision(Snapshot, Base):
    __tablename__ = "examinations_proposal"


Index("ix_report_examinations_attempt", ExamRow.started)

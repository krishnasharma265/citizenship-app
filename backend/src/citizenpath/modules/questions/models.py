from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from citizenpath.infrastructure.content import Snapshot
from citizenpath.infrastructure.database import Base


class QuestionRevision(Snapshot, Base):
    __tablename__ = "questions_question_revision"


class PracticeSession(Base):
    __tablename__ = "questions_practice_session"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    learner: Mapped[UUID | None] = mapped_column(ForeignKey("users_account.id", ondelete="CASCADE"))
    guest_digest: Mapped[str | None]
    locale: Mapped[str]
    size: Mapped[int]
    started: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    completed: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        CheckConstraint("(learner IS NULL) <> (guest_digest IS NULL)"),
        CheckConstraint("locale IN ('en','fr') AND size BETWEEN 1 AND 50"),
        CheckConstraint("completed IS NULL OR completed >= started"),
        Index("ix_practice_history", "learner", "started", "id"),
    )


class Turn(Base):
    __tablename__ = "questions_practice_turn"
    session: Mapped[UUID] = mapped_column(
        ForeignKey("questions_practice_session.id", ondelete="CASCADE"), primary_key=True
    )
    revision: Mapped[UUID] = mapped_column(
        ForeignKey("questions_question_revision.release_id"), primary_key=True
    )
    ordinal: Mapped[int]
    ordering: Mapped[list[int]] = mapped_column(JSONB)
    submission: Mapped[UUID | None] = mapped_column(unique=True)
    choice_digest: Mapped[str | None]
    correct: Mapped[bool | None]
    answered: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        UniqueConstraint("session", "ordinal"),
        CheckConstraint(
            "ordinal BETWEEN 1 AND 50 AND jsonb_array_length(ordering) BETWEEN 2 AND 8"
        ),
        CheckConstraint(
            "(submission IS NULL) = (answered IS NULL) AND "
            "(submission IS NULL) = (choice_digest IS NULL) AND "
            "(answered IS NOT NULL OR correct IS NULL)"
        ),
    )


Index("ix_report_questions_practice_session", PracticeSession.started)

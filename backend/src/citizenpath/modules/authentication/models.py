from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from citizenpath.infrastructure.database import Base


class Credential(Base):
    __tablename__ = "auth_credential"
    __table_args__ = (
        CheckConstraint("email=lower(email)"),
        CheckConstraint("role IN ('learner','editor','reviewer','auditor','administrator')"),
    )
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users_account.id"), primary_key=True)
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    role: Mapped[str] = mapped_column(default="learner")
    factor: Mapped[bytes | None]
    last_step: Mapped[int | None]
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Session(Base):
    __tablename__ = "auth_session"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users_account.id"), index=True)
    role: Mapped[str]
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    idle_until: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked: Mapped[bool] = mapped_column(default=False)


class Refresh(Base):
    __tablename__ = "auth_refresh"
    digest: Mapped[str] = mapped_column(primary_key=True)
    session_id: Mapped[UUID] = mapped_column(
        ForeignKey("auth_session.id", ondelete="CASCADE"), index=True
    )
    used: Mapped[bool] = mapped_column(default=False)


class Action(Base):
    __tablename__ = "auth_action"
    digest: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users_account.id"), index=True)
    purpose: Mapped[str]
    expires: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Limit(Base):
    __tablename__ = "auth_throttle"
    bucket: Mapped[str] = mapped_column(primary_key=True)
    until: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    hits: Mapped[int]

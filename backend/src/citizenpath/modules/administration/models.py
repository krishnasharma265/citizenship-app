from datetime import date, datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from citizenpath.infrastructure.database import Base


class Identity(Base):
    __tablename__ = "publication_identity"
    key: Mapped[str] = mapped_column(primary_key=True)
    kind: Mapped[str]
    pool: Mapped[str | None]
    __table_args__ = (
        CheckConstraint(
            "kind in ('source','rule','chapter','topic','concept','lesson','guide','question')"
        ),
        CheckConstraint(
            "(kind='question' and pool is not null and pool in ('practice','mock')) "
            "or (kind!='question' and pool is null)"
        ),
        Index("ix_identity_kind_pool", "kind", "pool"),
    )


class Release(Base):
    __tablename__ = "publication_release"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(ForeignKey("publication_identity.key"))
    revision: Mapped[int]
    fingerprint: Mapped[str]
    position: Mapped[int]
    author: Mapped[UUID]
    reviewer: Mapped[UUID | None]
    state: Mapped[str]
    version: Mapped[int]
    effective_from: Mapped[date | None]
    effective_until: Mapped[date | None]
    review_due: Mapped[date]
    __table_args__ = (
        UniqueConstraint("key", "revision"),
        CheckConstraint("revision > 0 and version > 0"),
        CheckConstraint(
            "state in ('draft','in_review','published','withdrawn','rejected','superseded')"
        ),
        CheckConstraint("reviewer is null or reviewer <> author"),
        CheckConstraint(
            "state not in ('published','superseded','withdrawn') or reviewer is not null"
        ),
        Index(
            "uq_release_current", "key", unique=True, postgresql_where=text("state = 'published'")
        ),
        Index("ix_release_read", "state", "position", "key"),
        Index("ix_release_review", "review_due"),
    )


class Link(Base):
    __tablename__ = "publication_dependency"
    owner: Mapped[UUID] = mapped_column(ForeignKey("publication_release.id"), primary_key=True)
    target: Mapped[UUID] = mapped_column(
        ForeignKey("publication_release.id"), primary_key=True, index=True
    )
    __table_args__ = (CheckConstraint("owner <> target"),)


class Audit(Base):
    __tablename__ = "publication_audit"
    id: Mapped[int] = mapped_column(primary_key=True)
    release_id: Mapped[UUID] = mapped_column(ForeignKey("publication_release.id"), index=True)
    actor: Mapped[UUID]
    action: Mapped[str]
    reason: Mapped[str]
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

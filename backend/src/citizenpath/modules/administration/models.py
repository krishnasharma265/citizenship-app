from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from citizenpath.infrastructure.database import Base


class Identity(Base):
    __tablename__ = "publication_identity"
    key: Mapped[str] = mapped_column(primary_key=True)
    kind: Mapped[str]
    pool: Mapped[str | None]
    __table_args__ = (
        CheckConstraint(
            "kind in ('source','rule','chapter','topic','concept','lesson','guide','question',"
            "'specification')"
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
        CheckConstraint("state != 'approved' or reviewer is not null", name="approved_reviewer"),
        CheckConstraint("revision > 0 and version > 0"),
        CheckConstraint(
            "state in ('draft','in_review','approved','published','withdrawn',"
            "'rejected','superseded')"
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
    request_id: Mapped[UUID | None]
    outcome: Mapped[str | None]
    previous_state: Mapped[str | None]
    reviewer: Mapped[UUID | None]
    comment: Mapped[str | None]
    bilingual: Mapped[bool | None]


class ImportEvent(Base):
    """One immutable validation receipt and at most one final decision per import."""

    __tablename__ = "publication_import_event"
    import_id: Mapped[UUID] = mapped_column(primary_key=True)
    final: Mapped[bool] = mapped_column(primary_key=True)
    actor: Mapped[UUID]
    request_id: Mapped[UUID]
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    checksum: Mapped[str]
    schema_version: Mapped[int]
    content_type: Mapped[str]
    policy: Mapped[str]
    file_format: Mapped[str]
    outcome: Mapped[str]
    snapshot: Mapped[int] = mapped_column(BigInteger)
    result: Mapped[dict[str, object]] = mapped_column(JSONB)
    __table_args__ = (Index("ix_import_actor_at", "actor", "at"),)


class StaffEvent(Base):
    __tablename__ = "administration_event"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    actor: Mapped[UUID]
    request_id: Mapped[UUID]
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    action: Mapped[str]
    resource: Mapped[str]
    reason: Mapped[str]
    outcome: Mapped[str]
    previous: Mapped[str]


Index("ix_report_administration_event", StaffEvent.at)

Index("ix_report_publication_audit", Audit.at)

Index("ix_report_publication_import_event", ImportEvent.at)

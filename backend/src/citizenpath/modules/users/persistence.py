from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, Index, String, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from citizenpath.infrastructure.database import Base

from .public import Locale, Profile, Region


class Account(Base):
    __tablename__ = "users_account"
    __table_args__ = (
        CheckConstraint("status IN ('pending','active','suspended','closing')"),
        CheckConstraint("locale IN ('en','fr')"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    locale: Mapped[Locale] = mapped_column(String(2))
    region: Mapped[Region | None] = mapped_column(String(2))
    status: Mapped[str]
    version: Mapped[int] = mapped_column(default=1)
    registered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    closing_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)

    def snapshot(self) -> Profile:
        return Profile(self.id, self.locale, self.region, self.status, self.version)


class Users:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, locale: Locale) -> Profile:
        account = Account(locale=locale, status="pending")
        self.db.add(account)
        await self.db.flush()
        return account.snapshot()

    async def lock(self, uid: UUID) -> Profile | None:
        row = await self.db.get(Account, uid, with_for_update=True, populate_existing=True)
        return row.snapshot() if row else None

    async def transition(
        self, uid: UUID, status: Literal["active", "suspended", "closing"]
    ) -> None:
        row = await self.db.get(Account, uid, with_for_update=True)
        if not row or (row.status, status) not in {
            ("pending", "active"),
            ("active", "closing"),
            ("active", "suspended"),
            ("suspended", "active"),
        }:
            raise ValueError("Invalid account transition")
        row.status = status
        row.version += 1
        if status == "closing":
            row.closing_at = datetime.now(UTC)

    async def edit(self, uid: UUID, locale: Locale, region: Region | None) -> Profile:
        row = await self.db.get(Account, uid, with_for_update=True)
        if not row or row.status != "active":
            raise ValueError("Inactive account")
        row.locale = locale
        row.region = region
        row.version += 1
        return row.snapshot()

    async def next_closing(self) -> UUID | None:
        uid: UUID | None = await self.db.scalar(
            select(Account.id)
            .where(Account.status == "closing")
            .order_by(Account.closing_at)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        return uid

    async def erase(self, uid: UUID) -> None:
        row = await self.db.get(Account, uid, with_for_update=True)
        if row and row.status == "closing":
            await self.db.delete(row)


Index("ix_report_users_account", Account.registered_at)

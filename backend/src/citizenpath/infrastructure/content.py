"""Immutable document storage shared by feature-owned mapping adapters."""

from typing import Any
from uuid import UUID

from sqlalchemy import ForeignKey, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column


class Snapshot:
    release_id: Mapped[UUID] = mapped_column(ForeignKey("publication_release.id"), primary_key=True)
    document: Mapped[dict[str, Any]] = mapped_column(JSONB)


class Snapshots:
    def __init__(self, db: AsyncSession, model: type[Snapshot]) -> None:
        self.db = db
        self.model = model

    def add(self, identity: UUID, document: dict[str, Any]) -> None:
        row = self.model()
        row.release_id = identity
        row.document = document
        self.db.add(row)

    async def fetch(self, ids: list[UUID]) -> dict[UUID, dict[str, Any]]:
        rows = await self.db.execute(
            select(self.model.release_id, self.model.document).where(self.model.release_id.in_(ids))
        )
        return {r[0]: r[1] for r in rows}

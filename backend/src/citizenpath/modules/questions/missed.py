from typing import Protocol
from uuid import UUID

from citizenpath.content import Locale

from .public import Question


class CurrentPractice(Protocol):
    async def replacements(
        self, ids: list[UUID], offset: int, limit: int
    ) -> list[tuple[UUID, Question]]: ...


class Missed:
    def __init__(self, bank: CurrentPractice):
        self.bank = bank

    async def resolve(
        self, ids: list[UUID], locale: Locale, offset: int, limit: int
    ) -> list[dict[str, object]]:
        if not ids:
            return []
        current = await self.bank.replacements(ids, offset, limit)
        return [
            dict(q.prompt_only(rid, locale), key=q.key)
            for rid, q in current
            if q.pool == "practice"
        ]

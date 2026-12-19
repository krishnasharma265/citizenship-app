"""Transaction-scoped examination adapter. No practice side effects."""

from secrets import SystemRandom
from typing import Protocol
from uuid import UUID, uuid5

from citizenpath.content import Locale, Ref

from .grading import grade
from .public import Mark, MockItem, Question


class Inventory(Protocol):
    async def mock_documents(
        self, ids: list[UUID] | None, count: int, formats: tuple[str, ...]
    ) -> dict[UUID, Question]: ...
    async def resolve(self, ref: Ref, locale: Locale) -> dict[str, object] | None: ...


class MockQuestions:
    def __init__(self, inventory: Inventory):
        self.inventory = inventory

    async def draw(self, count: int, formats: tuple[str, ...]) -> list[MockItem]:
        docs = await self.inventory.mock_documents(None, count, formats)
        items = []
        for rid, q in docs.items():
            options = [uuid5(rid, str(i)) for i in range(len(q.options))]
            SystemRandom().shuffle(options)
            items.append(MockItem(revision=rid, identity=q.key, options=tuple(options)))
        return items

    async def present(self, items: tuple[MockItem, ...], locale: Locale) -> list[dict[str, object]]:
        ids = [i.revision for i in items]
        docs = await self.inventory.mock_documents(ids, len(ids), ())
        prompts = []
        for i in items:
            q = docs.get(i.revision)
            if not q or q.key != i.identity:
                return []
            options = {
                uuid5(i.revision, str(n)): o.label.read(locale) for n, o in enumerate(q.options)
            }
            prompts.append(
                dict(
                    id=i.revision,
                    prompt=q.prompt.read(locale),
                    format=q.format,
                    options=[dict(id=k, label=options[k]) for k in i.options],
                )
            )
        return prompts

    async def assess(
        self, items: tuple[MockItem, ...], locale: Locale, answers: dict[UUID, UUID]
    ) -> list[Mark]:
        docs = await self.inventory.mock_documents([i.revision for i in items], len(items), ())
        references: dict[Ref, dict[str, object]] = {}
        marks = []
        for i in items:
            q = docs.get(i.revision)
            if not q or i.identity != q.key:
                return []
            for ref in q.sources:
                if ref not in references:
                    source = await self.inventory.resolve(ref, locale)
                    if source is None:
                        return []
                    references[ref] = source
            feedback = grade(q, i.revision, answers.get(i.revision), locale)
            feedback["sources"] = [references[r] for r in q.sources]
            marks.append(
                Mark(correct=bool(feedback["correct"]), concepts=q.concepts, feedback=feedback)
            )
        return marks

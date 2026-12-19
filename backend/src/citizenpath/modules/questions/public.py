from typing import Literal, Protocol, Self
from uuid import UUID, uuid5

from pydantic import Field, model_validator

from citizenpath.content import Cited, Key, Kind, Locale, Ref, Translation, Value

Pool = Literal["practice", "mock"]


class Option(Value):
    key: Key
    label: Translation


class Question(Cited):
    kind: Literal["question"]
    format: Literal["multiple_choice", "true_false"]
    prompt: Translation
    options: tuple[Option, ...] = Field(min_length=2, max_length=8)
    correct: Key
    explanation: Translation
    pool: Pool
    difficulty: Literal["introductory", "intermediate", "advanced"]
    concepts: tuple[Ref, ...] = Field(min_length=1, max_length=64)

    @model_validator(mode="after")
    def valid_choices(self) -> Self:
        keys = {o.key for o in self.options}
        if len(keys) != len(self.options) or self.correct not in keys:
            raise ValueError("Expected unique choices and one valid answer")
        for labels in ([o.label.en for o in self.options], [o.label.fr for o in self.options]):
            if len({s.casefold() for s in labels}) != len(labels):
                raise ValueError("Duplicate translated choice")
        if self.format == "true_false":
            if {o.key: (o.label.en, o.label.fr) for o in self.options} != {
                "true": ("True", "Vrai"),
                "false": ("False", "Faux"),
            }:
                raise ValueError("Use the standard bilingual true/false options")
        return self

    def links(self) -> list[tuple[Kind, Ref]]:
        links = super().links()
        links.extend(("concept", c) for c in self.concepts)
        return links

    def prompt_only(self, identity: UUID, locale: Locale) -> dict[str, object]:
        # Never serialize the editorial model into learner responses.
        return {
            "id": identity,
            "format": self.format,
            "prompt": self.prompt.read(locale),
            "options": [
                {"id": uuid5(identity, str(i)), "label": o.label.read(locale)}
                for i, o in enumerate(self.options)
            ],
        }


class ApprovedQuestions(Protocol):
    async def select_questions(
        self, pool: Pool, locale: Locale, limit: int, concept: str | None = None
    ) -> list[dict[str, object]]: ...


class Selection(Value):
    locale: Locale
    length: int = Field(default=10, ge=1, le=50, strict=True)
    chapter: Key | None = None
    topic: Key | None = None
    concept: Key | None = None
    difficulty: Literal["introductory", "intermediate", "advanced"] | None = None


class PracticeBank(Protocol):
    async def candidates(self, filters: Selection) -> list[UUID]: ...
    async def pinned(self, revision: UUID) -> Question | None: ...
    async def resolve(self, ref: Ref, locale: Locale) -> dict[str, object] | None: ...


class MockItem(Value):
    revision: UUID
    identity: Key
    options: tuple[UUID, ...]


class Mark(Value):
    correct: bool
    concepts: tuple[Ref, ...]
    feedback: dict[str, object]


class MockBank(Protocol):
    async def draw(self, count: int, formats: tuple[str, ...]) -> list[MockItem]: ...
    async def present(
        self, items: tuple[MockItem, ...], locale: Locale
    ) -> list[dict[str, object]]: ...
    async def assess(
        self, items: tuple[MockItem, ...], locale: Locale, answers: dict[UUID, UUID]
    ) -> list[Mark]: ...

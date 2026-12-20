from typing import Literal

from pydantic import Field

from citizenpath.content import Cited, Kind, Ref, Translation


class Chapter(Cited):
    kind: Literal["chapter"]
    title: Translation


class Topic(Cited):
    kind: Literal["topic"]
    title: Translation
    chapter: Ref

    def links(self) -> list[tuple[Kind, Ref]]:
        return [*super().links(), ("chapter", self.chapter)]


class Concept(Cited):
    description: Translation | None = None
    kind: Literal["concept"]
    title: Translation
    topic: Ref
    prerequisites: tuple[Ref, ...] = Field(default=(), max_length=64)

    def links(self) -> list[tuple[Kind, Ref]]:
        links = super().links()
        links.append(("topic", self.topic))
        links.extend(("concept", p) for p in self.prerequisites)
        return links


class Lesson(Cited):
    kind: Literal["lesson"]
    title: Translation
    body: Translation
    topic: Ref
    concepts: tuple[Ref, ...] = Field(min_length=1, max_length=64)

    def links(self) -> list[tuple[Kind, Ref]]:
        links = super().links()
        links.append(("topic", self.topic))
        links.extend(("concept", c) for c in self.concepts)
        return links

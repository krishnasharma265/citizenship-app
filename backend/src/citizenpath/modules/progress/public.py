from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol
from uuid import UUID

from citizenpath.content import Ref


@dataclass(frozen=True)
class Observation:
    id: UUID
    learner: UUID
    revision: UUID
    concepts: tuple[Ref, ...]
    correct: bool | None
    occurred_at: datetime
    evidence: Literal["practice", "mock", "lesson"] = "practice"


class Recorder(Protocol):
    async def record_many(self, events: tuple[Observation, ...]) -> None: ...
    async def record(self, event: Observation) -> None: ...


@dataclass(frozen=True)
class Outcome:
    attempt: UUID
    specification: int
    occurred_at: datetime
    passed: bool
    percentage: float


@dataclass
class Curriculum:
    chapters: set[str]
    topics: set[str]
    concepts: set[str]
    # Exact concept revision -> stable topic and chapter.
    paths: dict[Ref, tuple[str, str]]
    lessons: dict[UUID, tuple[str, str, set[str]]]

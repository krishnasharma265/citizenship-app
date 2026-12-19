from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID, uuid5

from citizenpath.modules.progress.public import Observation, Recorder

from .public import Lesson


class PublishedLessons(Protocol):
    async def lesson(self, revision: UUID) -> Lesson | None: ...


class Completions:
    def __init__(self, lessons: PublishedLessons, recorder: Recorder):
        self.lessons = lessons
        self.recorder = recorder

    async def complete(self, uid: UUID, revision: UUID) -> bool:
        lesson = await self.lessons.lesson(revision)
        if lesson is None:
            return False
        await self.recorder.record(
            Observation(
                uuid5(uid, f"lesson:{revision}"),
                uid,
                revision,
                lesson.concepts,
                None,
                datetime.now(UTC),
                "lesson",
            )
        )
        return True

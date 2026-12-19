"""Independent Canadian preparation attempts. Callers supply one transaction per command."""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Literal, Protocol
from uuid import UUID, uuid4, uuid5

from pydantic import Field

from citizenpath.content import Locale, Value
from citizenpath.modules.progress.public import Observation, Recorder
from citizenpath.modules.questions.public import MockBank, MockItem


class Specification(Value):
    revision: int
    count: int = Field(gt=0)
    duration_seconds: int = Field(gt=0)
    threshold: int = Field(gt=0)
    languages: tuple[Locale, ...]
    formats: tuple[str, ...]
    policy: Literal["distinct_random_mock"]
    effective_from: date
    effective_until: date | None = None
    sources: tuple[str, ...]
    status: Literal["published", "draft", "retired"]

    def available(self, today: date, locale: Locale) -> bool:
        return (
            self.status == "published"
            and self.effective_from <= today
            and (self.effective_until is None or today < self.effective_until)
            and locale in self.languages
            and self.threshold <= self.count
        )


CURRENT = Specification(
    revision=1,
    count=20,
    duration_seconds=2700,
    threshold=15,
    languages=("en", "fr"),
    formats=("multiple_choice", "true_false"),
    policy="distinct_random_mock",
    effective_from=date(2026, 12, 18),
    sources=("B4", "B"),
    status="published",
)


class Refused(Exception):
    def __init__(self, code: str, status: int = 409):
        self.code = code
        self.status = status


@dataclass
class Attempt:
    id: UUID
    learner: UUID
    key: UUID
    locale: Locale
    spec: Specification
    started: datetime
    deadline: datetime
    items: tuple[MockItem, ...]
    version: int = 1
    state: str = "IN_PROGRESS"
    answers: dict[UUID, UUID] = field(default_factory=dict)
    result: dict[str, object] | None = None
    finalized: datetime | None = None

    def save(
        self, now: datetime, position: int, revision: UUID, choice: UUID, version: str
    ) -> None:
        if self.state != "IN_PROGRESS" or now >= self.deadline:
            raise Refused("attempt_closed")
        if version != f'"{self.version}"':
            raise Refused("stale_version", 412)
        if not 1 <= position <= len(self.items):
            raise Refused("unknown_position", 422)
        item = self.items[position - 1]
        if revision != item.revision or choice not in item.options:
            raise Refused("invalid_selection", 422)
        self.answers[revision] = choice
        self.version += 1

    def finish(self, now: datetime, correct: int | None) -> None:
        if self.state != "IN_PROGRESS":
            return
        self.version += 1
        self.finalized = now
        if correct is None:
            self.state = "INVALIDATED"
            return
        self.state = "COMPLETED"
        total = self.spec.count
        self.result = dict(
            reason="timeout" if now >= self.deadline else "manual",
            score=correct,
            total=total,
            percentage=round(100 * correct / total, 2),
            passed=correct >= self.spec.threshold,
            correct=correct,
            incorrect=total - correct,
            unanswered=total - len(self.answers),
            seconds_taken=int((min(now, self.deadline) - self.started).total_seconds()),
        )


class Store(Protocol):
    async def lock(
        self, learner: UUID, attempt: UUID | None = None, key: UUID | None = None
    ) -> Attempt | None: ...
    async def history(self, uid: UUID, offset: int, size: int) -> list[dict[str, object]]: ...
    async def now(self) -> datetime: ...
    async def write(self, a: Attempt, new: bool = False) -> None: ...


class Exams:
    def __init__(
        self, store: Store, bank: MockBank, progress: Recorder, spec: Specification | None = None
    ):
        self.store = store
        self.bank = bank
        self.progress = progress
        self.spec = spec or CURRENT

    async def overview(self, uid: UUID, offset: int) -> dict[str, object]:
        now = await self.store.now()
        languages = [lang for lang in self.spec.languages if self.spec.available(now.date(), lang)]
        rules = (
            dict(
                revision=self.spec.revision,
                count=self.spec.count,
                duration_seconds=self.spec.duration_seconds,
                threshold=self.spec.threshold,
                languages=languages,
                formats=self.spec.formats,
            )
            if languages
            else None
        )
        size = 20
        rows = await self.store.history(uid, offset, size + 1)
        return dict(
            server_time=now,
            specification=rules,
            items=rows[:size],
            next_offset=offset + size if len(rows) > size else None,
        )

    async def owned(self, uid: UUID, aid: UUID) -> Attempt:
        a = await self.store.lock(uid, attempt=aid)
        if a is None:
            raise Refused("attempt_not_found", 404)
        return a

    async def start(self, uid: UUID, key: UUID, locale: Locale) -> tuple[Attempt, bool]:
        prior = await self.store.lock(uid, key=key)
        if prior:
            if prior.locale != locale:
                raise Refused("key_reused")
            return prior, False
        spec = self.spec
        if not spec.available((await self.store.now()).date(), locale):
            raise Refused("spec_unavailable", 503)
        pins = tuple(await self.bank.draw(spec.count, spec.formats))
        if len(pins) != spec.count or len({p.identity for p in pins}) != spec.count:
            raise Refused("insufficient_inventory", 503)
        now = await self.store.now()
        if not spec.available(now.date(), locale):
            raise Refused("spec_unavailable", 503)
        a = Attempt(
            uuid4(),
            uid,
            key,
            locale,
            spec,
            now,
            now + timedelta(seconds=spec.duration_seconds),
            pins,
        )
        await self.store.write(a, new=True)
        return a, True

    async def answer(
        self, a: Attempt, position: int, revision: UUID, choice: UUID, version: str
    ) -> None:
        a.save(await self.store.now(), position, revision, choice, version)
        await self.store.write(a)

    async def finalize(self, a: Attempt, timeout_only: bool = False) -> None:
        if a.state != "IN_PROGRESS":
            return
        now = await self.store.now()
        if timeout_only and now < a.deadline:
            return
        marks = await self.bank.assess(a.items, a.locale, a.answers)
        if len(marks) != a.spec.count:
            a.finish(now, None)
        else:
            a.finish(now, sum(m.correct for m in marks))
        await self.store.write(a)
        if a.state == "COMPLETED":
            await self.progress.record_many(
                tuple(
                    Observation(
                        uuid5(a.id, str(item.revision)),
                        a.learner,
                        item.revision,
                        mark.concepts,
                        mark.correct,
                        now,
                        "mock",
                    )
                    for item, mark in zip(a.items, marks, strict=True)
                )
            )

    async def view(self, a: Attempt) -> dict[str, object]:
        now = await self.store.now()
        data: dict[str, object] = dict(
            id=a.id,
            state=a.state,
            version=a.version,
            locale=a.locale,
            specification=a.spec.revision,
            started=a.started,
            deadline=a.deadline,
            server_time=now,
        )
        if a.finalized:
            data["finalized"] = a.finalized
            data["reason"] = "timeout" if a.finalized >= a.deadline else "manual"
        if a.state == "INVALIDATED":
            return data
        if a.state == "IN_PROGRESS" and now >= a.deadline:
            data["awaiting_finalization"] = True
            return data
        prompts = await self.bank.present(a.items, a.locale)
        if a.result:
            data["result"] = a.result
        if not prompts:
            data["content_unavailable"] = True
            return data
        for index, (prompt, item) in enumerate(zip(prompts, a.items, strict=True), 1):
            prompt.update(position=index, choice=a.answers.get(item.revision))
        if a.state == "COMPLETED":
            marks = await self.bank.assess(a.items, a.locale, a.answers)
            if marks:
                data["review"] = [
                    dict(p, **m.feedback) for p, m in zip(prompts, marks, strict=True)
                ]
        else:
            data["questions"] = prompts
        return data

"""Practice use cases share the caller's transaction with the observation recorder."""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import UUID, uuid4, uuid5

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from citizenpath.content import Locale
from citizenpath.modules.progress.public import Observation, Recorder

from .grading import grade
from .models import PracticeSession, QuestionRevision, Turn
from .public import PracticeBank, Question, Selection

GUEST_TTL = timedelta(hours=2)


class Declined(Exception):
    def __init__(self, code: str, status: int = 409):
        self.code = code
        self.status = status


async def prune_guests(db: AsyncSession) -> None:
    await db.execute(
        delete(PracticeSession).where(
            PracticeSession.learner.is_(None),
            PracticeSession.started <= datetime.now(UTC) - GUEST_TTL,
        )
    )


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class Practice:
    def __init__(self, db: AsyncSession, bank: PracticeBank, progress: Recorder):
        self.db = db
        self.bank = bank
        self.progress = progress

    async def start(self, uid: UUID | None, filters: Selection) -> dict[str, object]:
        ids = await self.bank.candidates(filters)
        if len(ids) != filters.length:
            raise Declined("insufficient_questions")
        guest = secrets.token_urlsafe(32) if uid is None else None
        sid = uuid4()
        session = PracticeSession(
            id=sid,
            learner=uid,
            guest_digest=digest(guest) if guest else None,
            locale=filters.locale,
            size=len(ids),
            started=datetime.now(UTC),
        )
        self.db.add(session)
        await self.db.flush()
        rows = await self.db.execute(
            select(QuestionRevision.release_id, QuestionRevision.document["options"]).where(
                QuestionRevision.release_id.in_(ids)
            )
        )
        sizes = {r: len(opts) for r, opts in rows}
        for index, revision in enumerate(ids, 1):
            order = list(range(sizes[revision]))
            secrets.SystemRandom().shuffle(order)
            self.db.add(Turn(session=sid, revision=revision, ordinal=index, ordering=order))
        await self.db.flush()
        result = await self.resume(session)
        if guest:
            result["guest_token"] = guest
        return result

    async def owned(self, sid: UUID, uid: UUID | None, guest: str | None) -> PracticeSession:
        stmt = select(PracticeSession).where(
            PracticeSession.id == sid, PracticeSession.learner == uid
        )
        if uid is None:
            stmt = stmt.where(PracticeSession.guest_digest == digest(guest or ""))
        row = await self.db.scalar(stmt.with_for_update())
        if not row or (uid is None and row.started <= datetime.now(UTC) - GUEST_TTL):
            raise Declined("practice_not_found", 404)
        return row

    async def current(self, sid: UUID) -> Turn | None:
        result: Turn | None = await self.db.scalar(
            select(Turn)
            .where(Turn.session == sid, Turn.answered.is_(None))
            .order_by(Turn.ordinal)
            .limit(1)
        )
        return result

    async def valid(self, revision: UUID) -> Question:
        doc = await self.bank.pinned(revision)
        if doc is None:
            raise Declined("content_unavailable", 410)
        return doc

    async def resume(self, row: PracticeSession) -> dict[str, object]:
        result: dict[str, object] = {
            "id": row.id,
            "locale": row.locale,
            "length": row.size,
            "completed": row.completed is not None,
        }
        turn = await self.current(row.id)
        if turn:
            doc = await self.valid(turn.revision)
            prompt = doc.prompt_only(turn.revision, cast(Locale, row.locale))
            options = cast(list[object], prompt["options"])
            prompt["options"] = [options[i] for i in turn.ordering]
            result.update(question=prompt, position=turn.ordinal)
        return result

    async def answer(
        self, row: PracticeSession, revision: UUID, choice: UUID, key: UUID, guest: str | None
    ) -> dict[str, object]:
        turn = await self.db.get(Turn, (row.id, revision))
        submission = uuid5(row.learner or row.id, str(key))
        proof = hmac.digest((guest or str(row.id)).encode(), choice.bytes, "sha256").hex()
        if not turn:
            raise Declined("unserved_revision")
        if turn.answered:
            if submission != turn.submission or proof != turn.choice_digest:
                raise Declined("answer_conflict")
        elif row.completed or turn is not await self.current(row.id):
            raise Declined("out_of_sequence")
        elif await self.db.scalar(select(Turn.session).where(Turn.submission == submission)):
            raise Declined("key_reused")
        doc = await self.valid(revision)
        locale = cast(Locale, row.locale)
        try:
            feedback = grade(doc, revision, choice, locale)
        except ValueError:
            raise Declined("unknown_choice", 422) from None
        sources = []
        for ref in doc.sources:
            source = await self.bank.resolve(ref, locale)
            if source is None:
                raise Declined("content_unavailable", 410)
            sources.append(source)
        if turn.answered is None:
            turn.submission = submission
            turn.choice_digest = proof
            turn.answered = datetime.now(UTC)
            if turn.ordinal == row.size:
                row.completed = turn.answered
            if row.learner:
                turn.correct = bool(feedback["correct"])
                await self.db.flush()
                await self.progress.record(
                    Observation(
                        submission, row.learner, revision, doc.concepts, turn.correct, turn.answered
                    )
                )
        return dict(feedback, sources=sources, completed=turn.ordinal == row.size)

    async def history(self, uid: UUID, offset: int) -> list[dict[str, object]]:
        sessions = list(
            await self.db.scalars(
                select(PracticeSession)
                .where(PracticeSession.learner == uid)
                .order_by(PracticeSession.started.desc(), PracticeSession.id.desc())
                .offset(offset)
                .limit(20)
            )
        )
        turns = await self.db.scalars(
            select(Turn)
            .where(Turn.session.in_([s.id for s in sessions]), Turn.answered.is_not(None))
            .order_by(Turn.ordinal)
        )
        results: dict[UUID, list[dict[str, object]]] = {}
        for t in turns:
            results.setdefault(t.session, []).append(
                dict(revision=t.revision, correct=t.correct, answered=t.answered)
            )
        return [
            dict(
                id=s.id,
                started=s.started,
                completed_at=s.completed,
                locale=s.locale,
                length=s.size,
                results=results.get(s.id, []),
            )
            for s in sessions
        ]

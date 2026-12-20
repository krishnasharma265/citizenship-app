import logging
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import partial

from fastapi import FastAPI
from pydantic import ValidationError
from pydantic_settings import SettingsError
from sqlalchemy import func, select

from citizenpath.api.app import build_app
from citizenpath.api.content import problem_handler
from citizenpath.api.examinations import refused
from citizenpath.api.identity import Scope, router
from citizenpath.api.practice import declined
from citizenpath.infrastructure.content import Snapshot, Snapshots
from citizenpath.infrastructure.database import create_engine, create_sessions, is_ready
from citizenpath.infrastructure.unit_of_work import UnitOfWork, unit_of_work
from citizenpath.modules.administration.persistence import Catalog
from citizenpath.modules.administration.public import Problem
from citizenpath.modules.authentication.crypto import Crypto
from citizenpath.modules.authentication.persistence import PostgresStore
from citizenpath.modules.authentication.service import Auth
from citizenpath.modules.citizenship_guidance.models import GuideRevision
from citizenpath.modules.examinations.models import Attempts, ExamRow, ProposalRevision
from citizenpath.modules.examinations.service import Exams, Refused
from citizenpath.modules.learning.completion import Completions
from citizenpath.modules.learning.models import (
    ChapterRevision,
    ConceptRevision,
    LessonRevision,
    TopicRevision,
)
from citizenpath.modules.legal_content.models import RuleRevision, SourceRevision
from citizenpath.modules.notifications.outbox import Outbox
from citizenpath.modules.progress.models import Observations
from citizenpath.modules.questions.missed import Missed
from citizenpath.modules.questions.mock import MockQuestions
from citizenpath.modules.questions.models import QuestionRevision
from citizenpath.modules.questions.practice import Declined, Practice
from citizenpath.modules.users.persistence import Account, Users
from citizenpath.settings import Settings


def catalog(tx: UnitOfWork, *, testing: bool = False) -> Catalog:
    tables: dict[str, type[Snapshot]] = {
        "source": SourceRevision,
        "rule": RuleRevision,
        "chapter": ChapterRevision,
        "topic": TopicRevision,
        "concept": ConceptRevision,
        "lesson": LessonRevision,
        "question": QuestionRevision,
        "specification": ProposalRevision,
        "guide": GuideRevision,
    }
    return Catalog(
        tx.session, {k: Snapshots(tx.session, v) for k, v in tables.items()}, testing=testing
    )


def bind(crypto: Crypto, tx: UnitOfWork, *, testing: bool = False) -> Scope:
    users = Users(tx.session)
    bank = catalog(tx, testing=testing)
    observations = Observations(tx.session)
    attempts = Attempts(tx.session)
    return Scope(
        tx,
        Auth(PostgresStore(tx.session), users, Outbox(tx.session, crypto.cipher), crypto),
        users,
        bank,
        Practice(tx.session, bank, observations),
        Exams(attempts, MockQuestions(bank), observations),
        observations,
        attempts,
        Completions(bank, observations),
        Missed(bank),
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    """Uvicorn factory. Each application owns its settings and logging sink."""
    if settings is None:
        try:
            settings = Settings()
        except ValidationError, SettingsError:
            raise RuntimeError("Invalid CitizenPath runtime configuration") from None

    logger = logging.Logger("citizenpath", level=settings.log_level)
    logger.addHandler(logging.StreamHandler(sys.stdout))

    @asynccontextmanager
    async def resources(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(settings)
        try:
            app.state.unit_of_work = partial(unit_of_work, create_sessions(engine))
            app.state.check_database = partial(is_ready, engine, settings.connection_timeout)
            yield
        finally:
            await engine.dispose()
            del app.state.unit_of_work
            del app.state.check_database

    app = build_app(settings, logger, resources)
    app.add_exception_handler(Problem, problem_handler)
    app.add_exception_handler(Declined, declined)
    app.add_exception_handler(Refused, refused)
    crypto = Crypto(settings)
    app.include_router(
        router(settings, crypto, partial(bind, crypto, testing=settings.environment == "testing")),
        prefix="",
    )
    return app


async def finalize_due(tx: UnitOfWork) -> bool:
    # Lock the account first, just like authenticated traffic and account erasure.
    row = (
        await tx.session.execute(
            select(ExamRow.learner, ExamRow.id)
            .join(Account, Account.id == ExamRow.learner)
            .where(ExamRow.state == "IN_PROGRESS", ExamRow.deadline <= func.now())
            .order_by(ExamRow.deadline, ExamRow.id)
            .limit(1)
            .with_for_update(of=Account, skip_locked=True)
        )
    ).first()
    if row is None:
        return False
    exams = Exams(Attempts(tx.session), MockQuestions(catalog(tx)), Observations(tx.session))
    attempt = await exams.owned(row[0], row[1])
    await exams.finalize(attempt, timeout_only=True)
    await tx.commit()
    return True

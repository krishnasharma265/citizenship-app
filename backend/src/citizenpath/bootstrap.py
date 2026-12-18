import logging
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import partial

from fastapi import FastAPI
from pydantic import ValidationError
from pydantic_settings import SettingsError

from citizenpath.api.app import build_app
from citizenpath.api.content import problem_handler
from citizenpath.api.identity import Scope, router
from citizenpath.infrastructure.content import Snapshot, Snapshots
from citizenpath.infrastructure.database import create_engine, create_sessions, is_ready
from citizenpath.infrastructure.unit_of_work import UnitOfWork, unit_of_work
from citizenpath.modules.administration.persistence import Catalog
from citizenpath.modules.administration.public import Problem
from citizenpath.modules.authentication.crypto import Crypto
from citizenpath.modules.authentication.persistence import PostgresStore
from citizenpath.modules.authentication.service import Auth
from citizenpath.modules.citizenship_guidance.models import GuideRevision
from citizenpath.modules.learning.models import (
    ChapterRevision,
    ConceptRevision,
    LessonRevision,
    TopicRevision,
)
from citizenpath.modules.legal_content.models import RuleRevision, SourceRevision
from citizenpath.modules.notifications.outbox import Outbox
from citizenpath.modules.questions.models import QuestionRevision
from citizenpath.modules.users.persistence import Users
from citizenpath.settings import Settings


def catalog(tx: UnitOfWork) -> Catalog:
    tables: dict[str, type[Snapshot]] = {
        "source": SourceRevision,
        "rule": RuleRevision,
        "chapter": ChapterRevision,
        "topic": TopicRevision,
        "concept": ConceptRevision,
        "lesson": LessonRevision,
        "question": QuestionRevision,
        "guide": GuideRevision,
    }
    return Catalog(tx.session, {k: Snapshots(tx.session, v) for k, v in tables.items()})


def bind(crypto: Crypto, tx: UnitOfWork) -> Scope:
    users = Users(tx.session)
    return Scope(
        tx,
        Auth(PostgresStore(tx.session), users, Outbox(tx.session, crypto.cipher), crypto),
        users,
        catalog(tx),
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
    crypto = Crypto(settings)
    app.include_router(router(settings, crypto, partial(bind, crypto)), prefix="")
    return app

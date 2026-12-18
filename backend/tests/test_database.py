import asyncio
import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import Request
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, InvalidRequestError
from sqlalchemy.pool import QueuePool

from citizenpath.bootstrap import create_app
from citizenpath.infrastructure.database import create_engine, create_sessions, is_ready
from citizenpath.infrastructure.unit_of_work import unit_of_work
from citizenpath.settings import Settings


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in list(os.environ):
        if name.startswith("CITIZENPATH_"):
            monkeypatch.delenv(name)
    monkeypatch.setenv("CITIZENPATH_ENVIRONMENT", "testing")
    monkeypatch.setenv(
        "CITIZENPATH_DATABASE_URL",
        "postgresql+asyncpg://unused:private-value@127.0.0.1:1/unavailable",
    )


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("POOL_SIZE", "0"),
        ("MAX_OVERFLOW", "-1"),
        ("POOL_TIMEOUT", "0"),
        ("CONNECTION_TIMEOUT", "nan"),
        ("DATABASE_URL", "sqlite://"),
        ("DATABASE_URL", "postgresql+asyncpg://user@localhost/db"),
        ("DATABASE_URL", "postgresql+asyncpg://user:pw@localhost:99999/db"),
    ],
)
def test_invalid_settings(monkeypatch: pytest.MonkeyPatch, key: str, value: str) -> None:
    monkeypatch.setenv("CITIZENPATH_" + key, value)
    with pytest.raises(ValidationError):
        Settings()


def test_failed_connection(capsys: pytest.CaptureFixture[str]) -> None:
    assert "private-value" not in repr(Settings())
    with TestClient(create_app(), base_url="http://localhost") as client:
        result = client.get("/health/ready")
        assert result.status_code == 503
        assert result.json() == {
            "code": "unavailable",
            "message": "Service unavailable.",
            "request_id": result.headers["x-request-id"],
        }
        assert client.get("/health/live").status_code == 200
    output = capsys.readouterr().out
    for sensitive in ("private-value", "postgresql", "SELECT", "ConnectionRefused"):
        assert sensitive not in output


@pytest.fixture
def postgres(monkeypatch: pytest.MonkeyPatch) -> Settings:
    password = os.getenv("POSTGRES_TEST_PASSWORD")
    if not password:
        pytest.skip("Set POSTGRES_TEST_PASSWORD and start postgres-test to run integration tests")
    from urllib.parse import quote

    monkeypatch.setenv(
        "CITIZENPATH_DATABASE_URL",
        f"postgresql+asyncpg://cp_test:{quote(password, safe='')}@127.0.0.1:55433/cp_test",
    )
    return Settings(pool_size=1, max_overflow=0, pool_timeout=1)


def test_ready_and_disposal(postgres: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    engine = create_engine(postgres)
    monkeypatch.setattr("citizenpath.bootstrap.create_engine", lambda _: engine)
    app = create_app(postgres)

    @app.get("/probe")
    async def probe(request: Request) -> dict[str, int]:
        async with request.app.state.unit_of_work() as work:
            value = await work.session.scalar(text("SELECT 42"))
            return {"value": value}

    with TestClient(app, base_url="http://localhost") as client:
        pool = engine.pool
        assert isinstance(pool, QueuePool)
        assert client.get("/probe").json() == {"value": 42}
        assert client.get("/health/ready").status_code == 200
        assert pool.checkedout() == 0
        assert pool.checkedin() == 1
    assert pool.checkedin() == 0
    assert engine.pool is not pool
    assert not hasattr(app.state, "unit_of_work")


def test_transactions(postgres: Settings) -> None:
    async def exercise() -> None:
        engine = create_engine(postgres)
        sessions = create_sessions(engine)
        try:
            assert await is_ready(engine, 2)
            # One physical connection keeps the probe temporary and local to this test.
            async with unit_of_work(sessions) as work:
                await work.session.execute(text("CREATE TEMP TABLE probe (id int PRIMARY KEY)"))
                await work.session.execute(text("INSERT INTO probe VALUES (1)"))
                await work.commit()
            assert not work.session.in_transaction()
            with pytest.raises(InvalidRequestError):
                await work.session.begin()

            async with unit_of_work(sessions) as work:
                await work.session.execute(text("INSERT INTO probe VALUES (2)"))
                await work.rollback()
            async with unit_of_work(sessions) as work:
                await work.session.execute(text("INSERT INTO probe VALUES (3)"))
            with pytest.raises(RuntimeError, match="abort"):
                async with unit_of_work(sessions) as work:
                    await work.session.execute(text("INSERT INTO probe VALUES (4)"))
                    raise RuntimeError("abort")
            with pytest.raises(IntegrityError):
                async with unit_of_work(sessions) as work:
                    await work.session.execute(text("INSERT INTO probe VALUES (1)"))
            async with unit_of_work(sessions) as work:
                rows = await work.session.scalars(text("SELECT id FROM probe"))
                assert rows.all() == [1]
        finally:
            await engine.dispose()

    asyncio.run(exercise())


def test_migrations(postgres: Settings) -> None:
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    history = ScriptDirectory.from_config(config)
    assert len(history.get_heads()) <= 1
    assert all(
        not rev.is_merge_point and not rev.is_branch_point for rev in history.walk_revisions()
    )
    command.upgrade(config, "head")
    command.upgrade(config, "head")
    command.check(config)

import os
import secrets
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import quote

import pytest
from alembic import command
from alembic.config import Config
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import delete

from citizenpath.bootstrap import create_app
from citizenpath.modules.authentication.models import Limit
from citizenpath.modules.notifications.models import Delivery
from citizenpath.settings import Settings


@pytest.fixture
def config(monkeypatch: pytest.MonkeyPatch) -> Settings:
    for name in list(os.environ):
        if name.startswith("CITIZENPATH_"):
            monkeypatch.delenv(name)
    password = quote(os.getenv("POSTGRES_TEST_PASSWORD", "unused"), safe="")
    monkeypatch.setenv(
        "CITIZENPATH_DATABASE_URL",
        f"postgresql+asyncpg://cp_test:{password}@127.0.0.1:55433/cp_test",
    )
    monkeypatch.setenv("CITIZENPATH_ENVIRONMENT", "testing")
    monkeypatch.setenv("CITIZENPATH_JWT_KEY", secrets.token_hex(32))
    monkeypatch.setenv("CITIZENPATH_ENVELOPE_KEY", Fernet.generate_key().decode())
    return Settings(mail_mode="testing")


@pytest.fixture
def client(config: Settings) -> Iterator[TestClient]:
    if not os.getenv("POSTGRES_TEST_PASSWORD"):
        pytest.skip("Requires isolated PostgreSQL")
    command.upgrade(Config(str(Path(__file__).resolve().parents[1] / "alembic.ini")), "head")
    app = create_app(config)
    with TestClient(app, base_url=config.public_origin + "/api/v1/") as c:

        async def clean() -> None:
            async with app.state.unit_of_work() as work:
                await work.session.execute(delete(Delivery))
                await work.session.execute(delete(Limit))
                await work.commit()

        assert c.portal
        c.portal.call(clean)
        c.headers["Origin"] = config.public_origin
        c.headers["X-CSRF-Token"] = c.get("auth/context").json()["csrf_token"]
        yield c

import json

import pytest
from cryptography.fernet import Fernet
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from citizenpath.bootstrap import create_app
from citizenpath.settings import Settings


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CITIZENPATH_JWT_KEY", "X" * 48)
    monkeypatch.setenv("CITIZENPATH_ENVELOPE_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("CITIZENPATH_DATABASE_URL", "postgresql+asyncpg://test:test@localhost/test")
    for key in ("ENVIRONMENT", "LOG_LEVEL", "TRUSTED_HOSTS", "MAIL_MODE", "PUBLIC_ORIGIN"):
        monkeypatch.delenv("CITIZENPATH_" + key, raising=False)


def test_defaults_and_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    assert Settings().environment == "development"
    monkeypatch.setenv("CITIZENPATH_ENVIRONMENT", "testing")
    assert Settings().environment == "testing"
    assert Settings(environment="development").environment == "development"


@pytest.mark.parametrize("hosts", [(), ("*",), ("",), ("host:8000",), ("bad host",)])
def test_invalid_hosts(hosts: tuple[str, ...]) -> None:
    with pytest.raises(ValidationError):
        Settings(trusted_hosts=hosts)


def test_bad_configuration_is_safe(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CITIZENPATH_ENVIRONMENT", "secret-invalid")
    with pytest.raises(RuntimeError, match="Invalid CitizenPath") as error:
        create_app()
    assert "secret-invalid" not in str(error.value)


def test_production_requires_host() -> None:
    with pytest.raises(ValidationError):
        Settings(environment="production")


def test_production_isolation(monkeypatch: pytest.MonkeyPatch) -> None:
    for key, value in {
        "PUBLIC_ORIGIN": "https://service.example",
        "MAIL_MODE": "smtp",
        "SMTP_HOST": "smtp.example",
        "SMTP_USER": "test",
        "SMTP_PASSWORD": "test",
        "MAIL_SENDER": "test@example.org",
    }.items():
        monkeypatch.setenv("CITIZENPATH_" + key, value)
    monkeypatch.setenv("CITIZENPATH_ENVIRONMENT", "production")
    monkeypatch.setenv("CITIZENPATH_TRUSTED_HOSTS", '["service.example"]')
    app = create_app()
    with TestClient(app, base_url="https://service.example") as client:
        assert client.get("/health/live").status_code == 200
        assert client.get("/docs").status_code == 404
        assert client.get("/health/live", headers={"host": "evil.example"}).status_code == 400
    assert create_app(Settings(environment="testing")).openapi_url == "/openapi.json"


def test_health_and_lifecycle(capsys: pytest.CaptureFixture[str]) -> None:
    with TestClient(create_app(), base_url="http://localhost") as client:
        result = client.get("/health/live?token=private-data")
        assert result.status_code == 200
        assert result.json() == {"status": "ok"}
        assert result.headers["cache-control"] == "no-store"
    output = capsys.readouterr().out
    assert "private-data" not in output
    logs = [json.loads(line) for line in output.splitlines()]
    assert [item["event"] for item in logs] == ["started", "request", "stopped"]
    assert logs[1]["request_id"] == result.headers["x-request-id"]


def test_safe_errors(capsys: pytest.CaptureFixture[str]) -> None:
    app = create_app(Settings(environment="testing"))

    @app.get("/broken")
    async def broken() -> None:
        raise RuntimeError("sensitive")

    @app.get("/denied")
    async def denied() -> None:
        raise HTTPException(403, "sensitive")

    @app.get("/input")
    async def validate(value: int) -> int:
        return value

    with TestClient(app, base_url="http://localhost") as client:
        for path, status in [
            ("/broken", 500),
            ("/denied", 403),
            ("/input?value=sensitive", 422),
            ("/sensitive", 404),
        ]:
            response = client.get(path, headers={"authorization": "sensitive"})
            assert response.status_code == status
            assert response.json()["request_id"] == response.headers["x-request-id"]
            assert "sensitive" not in response.text
        assert "GET" in client.post("/health/live").headers["allow"]
    assert "sensitive" not in capsys.readouterr().out

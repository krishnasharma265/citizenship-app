from typing import Literal, Self
from urllib.parse import urlsplit

from cryptography.fernet import Fernet
from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CITIZENPATH_", frozen=True, extra="forbid", hide_input_in_errors=True
    )

    database_url: SecretStr
    pool_size: int = Field(default=5, ge=1, le=100)
    max_overflow: int = Field(default=5, ge=0, le=100)
    pool_timeout: float = Field(default=5, gt=0, le=120)
    connection_timeout: float = Field(default=3, gt=0, le=120)

    @field_validator("database_url")
    @classmethod
    def validate_url(cls, secret: SecretStr) -> SecretStr:
        try:
            url = make_url(secret.get_secret_value())
        except ArgumentError, ValueError:
            raise ValueError("Invalid PostgreSQL URL") from None
        if (
            url.drivername != "postgresql+asyncpg"
            or not all((url.username, url.password, url.host, url.database))
            or (url.port is not None and not 1 <= url.port <= 65535)
            or set(url.query) - {"ssl"}
            or url.query.get("ssl")
            not in (None, "disable", "prefer", "require", "verify-ca", "verify-full")
        ):
            raise ValueError("Expected a complete PostgreSQL asyncpg URL")
        return secret


class Settings(DatabaseSettings):
    progress_min_sample: int = Field(default=6, ge=2, le=1000)
    progress_low: int = Field(default=60, ge=1, le=99)
    progress_strong: int = Field(default=80, ge=1, le=100)
    progress_gain: int = Field(default=15, ge=1, le=100)
    environment: Literal["development", "testing", "production"] = "development"
    log_level: Literal["INFO", "WARNING", "ERROR"] = "INFO"
    trusted_hosts: tuple[str, ...] = ("localhost", "127.0.0.1")

    jwt_key: SecretStr | None = None
    envelope_key: SecretStr | None = None
    jwt_issuer: str = Field(default="citizenpath-ca", min_length=1)
    jwt_audience: str = Field(default="citizenpath-api", min_length=1)
    access_seconds: int = Field(default=600, ge=60, le=900)
    public_origin: str = "http://localhost:8000"
    mail_mode: Literal["development", "testing", "smtp"] = "development"
    smtp_host: str | None = None
    smtp_port: int = Field(default=465, ge=1, le=65535)
    smtp_user: str | None = None
    smtp_password: SecretStr | None = None
    mail_sender: str = "noreply@localhost"

    @model_validator(mode="after")
    def validate_hosts(self) -> Self:
        if self.progress_low >= self.progress_strong:
            raise ValueError("Progress thresholds must be ordered")
        if not self.trusted_hosts or any(
            not host or host != host.strip() or any(c in host for c in " */:@?#")
            for host in self.trusted_hosts
        ):
            raise ValueError("Provide explicit hostnames without ports or wildcards")
        if self.environment == "production" and not set(self.trusted_hosts).difference(
            {"localhost", "127.0.0.1"}
        ):
            raise ValueError("Production requires an explicit service hostname")
        origin = urlsplit(self.public_origin)
        if (
            origin.scheme not in {"https", "http"}
            or not origin.hostname
            or origin.username
            or origin.path
            or origin.query
            or origin.fragment
            or not origin.port
            and origin.netloc.endswith(":")
        ):
            raise ValueError("Provide an exact public origin")
        if self.jwt_key and len(self.jwt_key.get_secret_value().encode()) < 32:
            raise ValueError("JWT key must contain at least 32 bytes")
        if self.envelope_key:
            Fernet(self.envelope_key.get_secret_value())
            if self.envelope_key == self.jwt_key:
                raise ValueError("Independent keys required")
        if self.environment == "production" and (
            origin.scheme != "https" or self.mail_mode != "smtp"
        ):
            raise ValueError("Production requires HTTPS and SMTP")
        if self.environment != "testing" and not (self.jwt_key and self.envelope_key):
            raise ValueError("Configure independent JWT and envelope keys")
        if self.environment == "production" and (
            origin.hostname not in self.trusted_hosts or self.mail_sender.endswith("@localhost")
        ):
            raise ValueError("Configure a trusted public origin and production mail sender")
        if self.mail_mode == "testing" and self.environment != "testing":
            raise ValueError("Testing delivery restricted to tests")
        if self.mail_mode == "smtp" and not all(
            (self.smtp_host, self.smtp_user, self.smtp_password, self.mail_sender)
        ):
            raise ValueError("Missing SMTP configuration")
        return self

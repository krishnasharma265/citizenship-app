import asyncio
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher, Type
from argon2.exceptions import VerificationError
from cryptography.fernet import Fernet

from citizenpath.settings import Settings

from .public import Denied


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


class Crypto:
    def __init__(self, settings: Settings) -> None:
        self.key = (
            settings.jwt_key.get_secret_value() if settings.jwt_key else secrets.token_urlsafe(48)
        )
        self.cipher = Fernet(
            settings.envelope_key.get_secret_value()
            if settings.envelope_key
            else Fernet.generate_key()
        )
        self.issuer = settings.jwt_issuer
        self.audience = settings.jwt_audience
        self.seconds = settings.access_seconds
        self.hasher = PasswordHasher(type=Type.ID, memory_cost=65536, time_cost=3, parallelism=2)
        self.slots = asyncio.Semaphore(4)

    async def hash(self, password: str) -> str:
        async with self.slots:
            return await asyncio.to_thread(self.hasher.hash, password)

    async def matches(self, password: str, encoded: str) -> bool:
        async with self.slots:
            try:
                return await asyncio.to_thread(self.hasher.verify, encoded, password)
            except VerificationError:
                return False

    def issue(self, uid: UUID, sid: UUID) -> str:
        now = datetime.now(UTC)
        return jwt.encode(
            {
                "sub": str(uid),
                "sid": str(sid),
                "jti": str(uuid4()),
                "iss": self.issuer,
                "aud": self.audience,
                "iat": now,
                "exp": now + timedelta(seconds=self.seconds),
                "kind": "access",
            },
            self.key,
            algorithm="HS256",
        )

    def read(self, token: str) -> tuple[UUID, UUID]:
        try:
            claims = jwt.decode(
                token,
                self.key,
                algorithms=["HS256"],
                issuer=self.issuer,
                audience=self.audience,
                options={
                    "require": ["exp", "iat", "iss", "aud", "sid", "sub", "jti", "kind"],
                    "strict_aud": True,
                },
            )
            if claims["kind"] != "access":
                raise Denied
            return UUID(claims["sub"]), UUID(claims["sid"])
        except jwt.PyJWTError, ValueError, TypeError, AttributeError:
            raise Denied from None

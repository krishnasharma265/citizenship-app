"""Provision one fresh synthetic local account without a public role-change API."""

import argparse
import asyncio
import json
import os
import secrets
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pyotp
from sqlalchemy.engine import make_url

from citizenpath.infrastructure.database import create_engine, create_sessions
from citizenpath.modules.authentication.crypto import Crypto
from citizenpath.modules.authentication.models import Credential
from citizenpath.modules.users.persistence import Account
from citizenpath.settings import Settings


def inside_project(output: Path) -> bool:
    return Path(__file__).resolve().parents[2] in output.resolve().parents


async def provision(role: str, output: Path) -> None:
    config = Settings()
    url = make_url(config.database_url.get_secret_value())
    if (
        config.environment not in ("testing", "development")
        or config.mail_mode == "smtp"
        or config.public_origin != "http://localhost:5173"
        or url.host != "127.0.0.1"
        or url.database not in ("cp_admin_dev", "cp_admin_test")
        or not config.envelope_key
        or not config.jwt_key
        or (role == "learner" and config.environment != "testing")
        or role not in {"learner", "editor", "reviewer", "auditor", "administrator"}
        or inside_project(output)
    ):
        raise SystemExit("Requires a dedicated local admin database and private external file.")
    crypto = Crypto(config)
    uid = uuid4()
    email = f"{role}-{uid.hex}@example.org"
    password = secrets.token_urlsafe(24)
    seed = pyotp.random_base32() if role != "learner" else None
    hashed = await crypto.hash(password)
    engine = create_engine(config)
    try:
        with os.fdopen(os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as file:
            async with create_sessions(engine).begin() as db:
                db.add(Account(id=uid, locale="en", status="active"))
                await db.flush()
                db.add(
                    Credential(
                        user_id=uid,
                        email=email,
                        password_hash=hashed,
                        role=role,
                        verified_at=datetime.now(UTC),
                        factor=crypto.cipher.encrypt(seed.encode()) if seed else None,
                    )
                )
                json.dump(dict(email=email, password=password, seed=seed), file)
                file.flush()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "role", choices=["editor", "reviewer", "auditor", "administrator", "learner"]
    )
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    asyncio.run(provision(args.role, args.output))

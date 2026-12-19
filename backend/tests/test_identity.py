import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from citizenpath.integrations.email import MemoryEmail
from citizenpath.modules.authentication.crypto import Crypto
from citizenpath.modules.authentication.models import Credential
from citizenpath.modules.authentication.public import Actor, Denied
from citizenpath.modules.notifications.models import Delivery
from citizenpath.modules.notifications.outbox import Dispatcher
from citizenpath.modules.users.public import Profile
from citizenpath.settings import Settings
from citizenpath.workers.run import erase_one


def test_claims_and_rbac(config: Settings) -> None:
    crypto = Crypto(config)
    uid, sid = uuid4(), uuid4()
    raw = crypto.issue(uid, sid)
    assert crypto.read(raw) == (uid, sid)
    claims = jwt.decode(raw, crypto.key, algorithms=["HS256"], audience=config.jwt_audience)
    for bad in ({"aud": "other"}, {"iss": "other"}, {"exp": 0}, {"kind": "refresh"}):
        with pytest.raises(Denied):
            crypto.read(jwt.encode(claims | bad, crypto.key, algorithm="HS256"))
    for key, alg in [(crypto.key, "HS512"), ("a" * 64, "HS256")]:
        with pytest.raises(Denied):
            crypto.read(jwt.encode(claims, key, algorithm=alg))
    user = Profile(uid, "en", None, "active", 1)
    assert not Actor(user, sid, "learner").permits("content:approve")
    assert Actor(user, sid, "reviewer").permits("content:approve")
    assert not Actor(user, sid, "reviewer").permits("content:write")


def test_lifecycle(
    client: TestClient, config: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    c = client
    mail = MemoryEmail()
    crypto = Crypto(config)
    assert isinstance(c.app, FastAPI)
    worker = Dispatcher(c.app.state.unit_of_work, crypto.cipher, mail, config.public_origin)
    assert c.portal
    portal = c.portal

    def receive() -> str:
        job = portal.call(worker.claim)
        assert job
        portal.call(worker.deliver, *job)
        return mail.messages[-1][2].split("#token=")[1]

    account = {
        "email": f"Test{uuid4().hex}@example.org",
        "password": "correct horse battery staple",
    }
    assert c.get("me").status_code == 401
    assert (
        c.post(
            "auth/register", json=account, headers={"Origin": "https://evil.example"}
        ).status_code
        == 403
    )
    assert c.post("auth/register", json=account | {"role": "editor"}).status_code == 422
    assert c.post("auth/register", json=account | {"locale": "fr"}).status_code == 202
    account["email"] = account["email"].lower()
    assert c.post("auth/register", json=account).status_code == 202
    assert c.post("auth/session", json=account).status_code == 401
    token = receive()
    assert "Confirmer" in mail.messages[-1][1]
    assert not portal.call(worker.claim)
    assert c.post("auth/verify", json={"token": token}).status_code == 204
    assert c.post("auth/verify", json={"token": token}).status_code == 401

    def login() -> None:
        response = c.post("auth/session", json=account)
        assert response.status_code == 200
        assert "HttpOnly" in response.headers["set-cookie"]
        c.headers["authorization"] = "Bearer " + response.json()["access_token"]

    login()
    profile = c.get("me")
    assert profile.json()["locale"] == "fr"
    headers = {"If-Match": profile.headers["etag"]}
    assert c.patch("me", json={"region": "QC", "locale": "en"}, headers=headers).status_code == 200
    assert c.patch("me", json={"locale": "fr"}, headers=headers).status_code == 412
    old = c.cookies["cp_refresh"]
    rotated = c.post("auth/refresh")
    assert rotated.status_code == 200 and old != c.cookies["cp_refresh"]
    assert (
        c.post(
            "auth/refresh", headers={"cookie": f"cp_refresh={old}; cp_csrf={c.cookies['cp_csrf']}"}
        ).status_code
        == 401
    )
    assert c.get("me").status_code == 401
    assert c.post("auth/refresh").status_code == 401
    login()
    assert c.post("auth/recovery", json={"email": account["email"]}).status_code == 202
    reset = {"token": receive(), "password": "new secure passphrase"}
    assert c.post("auth/reset", json=reset).status_code == 204
    assert c.post("auth/reset", json=reset).status_code == 401
    assert c.get("me").status_code == 401
    assert c.post("auth/session", json=account).status_code == 401
    account["password"] = reset["password"]
    login()
    assert len(c.get("auth/sessions").json()) == 1
    assert c.delete("auth/session").status_code == 204
    assert c.get("me").status_code == 401
    login()
    assert c.request("DELETE", "me", json={"password": "wrong"}).status_code == 401
    assert c.request("DELETE", "me", json={"password": account["password"]}).status_code == 202
    assert c.get("me").status_code == 401

    async def erase() -> None:
        async with worker.work() as tx:
            assert await erase_one(tx, crypto)
        async with worker.work() as tx:
            assert not await tx.session.scalar(
                select(Credential).where(Credential.email == account["email"])
            )

    portal.call(erase)
    logs = capsys.readouterr().out
    for item in [account["email"], token, old, account["password"]]:
        assert item not in logs


def test_outbox_recovery(client: TestClient, config: Settings) -> None:
    class Broken(MemoryEmail):
        async def send(self, *args: object, **kwargs: object) -> None:
            raise TimeoutError

    assert isinstance(client.app, FastAPI)
    worker = Dispatcher(
        client.app.state.unit_of_work, Crypto(config).cipher, Broken(), config.public_origin
    )
    assert (
        client.post(
            "auth/register",
            json={"email": f"{uuid4()}@example.org", "password": "temporary example"},
        ).status_code
        == 202
    )

    async def exercise() -> None:
        job = await worker.claim()
        assert job and not await worker.claim()
        async with worker.work() as tx:
            row = await tx.session.get(Delivery, job[0])
            assert row and row.envelope and b"example.org" not in row.envelope
            row.lease_until = datetime.now(UTC) - timedelta(seconds=1)
            await tx.commit()
        retry = await worker.claim()
        assert retry and retry != job
        await worker.deliver(*job)
        await worker.deliver(*retry)
        async with worker.work() as tx:
            row = await tx.session.get(Delivery, job[0])
            assert row and row.state == "pending" and row.attempts == 2
            assert row.due > datetime.now(UTC)
            row.attempts = 4
            row.due = datetime.now(UTC) - timedelta(seconds=1)
            await tx.commit()
        final = await worker.claim()
        assert final
        await worker.deliver(*final)
        async with worker.work() as tx:
            row = await tx.session.get(Delivery, job[0])
            assert row and row.state == "failed" and row.attempts == 5 and row.envelope is None
            row.envelope = b"expired"
            row.state = "pending"
            row.expires = datetime.now(UTC) - timedelta(seconds=1)
            await tx.commit()
        assert not await worker.claim()
        async with worker.work() as tx:
            row = await tx.session.get(Delivery, job[0])
            assert row and row.state == "expired" and row.envelope is None

    assert client.portal
    client.portal.call(exercise)


def test_limits_and_csrf(client: TestClient) -> None:
    email = {"email": f"{uuid4()}@example.org"}
    assert (
        client.post("auth/recovery", json=email, headers={"X-CSRF-Token": "bad"}).status_code == 403
    )
    for _ in range(12):
        assert client.post("auth/recovery", json=email).status_code == 202
    assert client.post("auth/recovery", json=email).status_code == 429


def test_concurrent_rotation(client: TestClient, config: Settings) -> None:
    import asyncio

    from citizenpath.bootstrap import bind
    from citizenpath.modules.authentication.public import Reused

    assert isinstance(client.app, FastAPI)
    crypto = Crypto(config)
    mail = MemoryEmail()
    worker = Dispatcher(client.app.state.unit_of_work, crypto.cipher, mail, config.public_origin)

    async def race() -> None:
        email = f"{uuid4()}@example.org"
        password = secrets.token_urlsafe()
        async with worker.work() as tx:
            await bind(crypto, tx).auth.register(email, password, "en")
            await tx.commit()
        job = await worker.claim()
        assert job
        await worker.deliver(*job)
        async with worker.work() as tx:
            await bind(crypto, tx).auth.consume(mail.messages[0][2].split("#token=")[1], None)
            await tx.commit()
        async with worker.work() as tx:
            tokens = await bind(crypto, tx).auth.login(email, password, None)
            await tx.commit()

        async def rotate() -> bool:
            async with worker.work() as tx:
                try:
                    await bind(crypto, tx).auth.refresh(tokens.refresh)
                except Reused:
                    await tx.commit()
                    return False
                await tx.commit()
                return True

        assert sorted(await asyncio.gather(rotate(), rotate())) == [False, True]
        async with worker.work() as tx:
            with pytest.raises(Denied):
                await bind(crypto, tx).auth.current(*crypto.read(tokens.access))

    assert client.portal
    client.portal.call(race)


def test_staff_factor_and_inactive_account(client: TestClient, config: Settings) -> None:
    import pyotp

    from citizenpath.modules.users.persistence import Account

    assert isinstance(client.app, FastAPI)
    crypto = Crypto(config)
    mail = MemoryEmail()
    worker = Dispatcher(client.app.state.unit_of_work, crypto.cipher, mail, config.public_origin)
    account = {"email": f"{uuid4()}@example.org", "password": secrets.token_urlsafe()}
    assert client.post("auth/register", json=account).status_code == 202
    assert client.post("auth/recovery", json={"email": account["email"]}).status_code == 202
    assert client.portal
    portal = client.portal
    job = portal.call(worker.claim)
    assert job
    portal.call(worker.deliver, *job)
    replacement = secrets.token_urlsafe()
    token = mail.messages[-1][2].split("#token=")[1]
    assert (
        client.post("auth/reset", json={"token": token, "password": replacement}).status_code == 204
    )
    assert client.post("auth/session", json=account).status_code == 401
    account["password"] = replacement
    seed = pyotp.random_base32()

    async def update_user(suspend: bool) -> None:
        async with worker.work() as tx:
            cred = await tx.session.scalar(
                select(Credential).where(Credential.email == account["email"])
            )
            assert cred and cred.password_hash.startswith("$argon2id$")
            if suspend:
                row = await tx.session.get(Account, cred.user_id)
                assert row
                row.status = "suspended"
            else:
                cred.role = "reviewer"
                cred.factor = crypto.cipher.encrypt(seed.encode())
            await tx.commit()

    portal.call(update_user, False)
    assert client.post("auth/session", json=account).status_code == 401
    account["otp"] = pyotp.TOTP(seed).now()
    login = client.post("auth/session", json=account)
    assert login.status_code == 200
    assert client.post("auth/session", json=account).status_code == 401
    client.headers["Authorization"] = "Bearer " + login.json()["access_token"]
    assert client.get("me").status_code == 200
    portal.call(update_user, True)
    assert client.get("me").status_code == 401
    assert client.post("auth/refresh").status_code == 401


def test_resend_and_cookie_boundary(client: TestClient, config: Settings) -> None:
    c = client
    assert isinstance(c.app, FastAPI) and c.portal
    mail = MemoryEmail()
    worker = Dispatcher(c.app.state.unit_of_work, Crypto(config).cipher, mail, config.public_origin)

    def receive() -> str:
        assert c.portal
        job = c.portal.call(worker.claim)
        assert job
        c.portal.call(worker.deliver, *job)
        return mail.messages[-1][2].split("#token=")[1]

    account = {"email": f"{uuid4().hex}@example.org", "password": "a long passphrase"}
    for headers in ({"Origin": "null"}, {"X-CSRF-Token": ""}, {"Cookie": ""}):
        assert c.post("auth/resend", headers=headers, json=account).status_code == 403
    assert c.post("auth/resend", json=account).status_code == 202
    assert c.post("auth/register", json=account).status_code == 202
    old = receive()
    wrong = account | {"password": "bad passphrase"}
    assert c.post("auth/resend", json=wrong).status_code == 202
    assert not c.portal.call(worker.claim)
    assert c.post("auth/resend", json=account).status_code == 202
    assert c.post("auth/verify", json={"token": old}).status_code == 401
    assert c.post("auth/verify", json={"token": receive()}).status_code == 204
    assert c.post("auth/resend", json=account).status_code == 202
    assert not c.portal.call(worker.claim)
    login = c.post("auth/session", json=account)
    assert set(login.json()) == {"access_token", "token_type", "expires_in"}
    assert "samesite=strict" in login.headers["set-cookie"].lower()
    del c.headers["Origin"]
    assert c.post("auth/refresh").status_code == 403
    c.headers["Origin"] = config.public_origin
    c.headers["X-CSRF-Token"] = c.get("auth/context").json()["csrf_token"]
    assert c.post("auth/refresh").status_code == 200

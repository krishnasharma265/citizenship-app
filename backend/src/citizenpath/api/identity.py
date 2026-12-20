import hmac
import secrets
import time
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy.exc import IntegrityError

from citizenpath.api import content, examinations, practice, progress, staff
from citizenpath.infrastructure.staff import guard_close
from citizenpath.infrastructure.unit_of_work import UnitOfWork
from citizenpath.modules.administration.persistence import Catalog
from citizenpath.modules.authentication.crypto import Crypto
from citizenpath.modules.authentication.persistence import throttle
from citizenpath.modules.authentication.public import Actor, Denied, Reused, Tokens
from citizenpath.modules.authentication.service import Auth
from citizenpath.modules.examinations.models import Attempts
from citizenpath.modules.examinations.service import Exams
from citizenpath.modules.learning.completion import Completions
from citizenpath.modules.progress.analytics import Policy
from citizenpath.modules.progress.models import Observations
from citizenpath.modules.questions.missed import Missed
from citizenpath.modules.questions.practice import Practice
from citizenpath.modules.users.public import Accounts, Locale, Profile, Region
from citizenpath.settings import Settings


@dataclass
class Scope:
    tx: UnitOfWork
    auth: Auth
    users: Accounts
    catalog: Catalog
    practice: Practice
    exams: Exams
    observations: Observations
    attempts: Attempts
    completions: Completions
    missed: Missed


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Address(Input):
    email: EmailStr

    def normalized(self) -> str:
        return self.email.strip().lower()


class Resend(Address):
    password: str = Field(min_length=12, max_length=256)


class Registration(Resend):
    locale: Locale = "en"


class Confirm(Input):
    password: str = Field(min_length=1, max_length=256)
    otp: str | None = Field(default=None, pattern=r"^[0-9]{6}$")


class Login(Address, Confirm):
    pass


class TokenInput(Input):
    token: str = Field(min_length=32, max_length=128)


class Reset(TokenInput):
    password: str = Field(min_length=12, max_length=256)


class Preferences(Input):
    locale: Locale | None = None
    region: Region | None = None


def router(settings: Settings, crypto: Crypto, bind: Callable[[UnitOfWork], Scope]) -> APIRouter:
    secure = settings.public_origin.startswith("https://")
    prefix = "__Host-" if secure else ""
    csrf_cookie = prefix + "cp_csrf"
    refresh_cookie = prefix + "cp_refresh"

    def signature(data: str) -> str:
        return hmac.digest(
            crypto.key.encode(), b"citizenpath-context:" + data.encode(), "sha256"
        ).hex()

    def protect(request: Request) -> None:
        if request.method == "GET":
            return
        value = request.headers.get("X-CSRF-Token", "")
        data, _, mac = value.rpartition(".")
        timestamp = data.partition(".")[0]
        if (
            request.headers.get("origin") != settings.public_origin
            or not value.isascii()
            or not timestamp.isdecimal()
            or len(timestamp) > 11
            or not 0 <= time.time() - int(timestamp) < 900
            or not hmac.compare_digest(
                value.encode(), request.cookies.get(csrf_cookie, "").encode()
            )
            or not hmac.compare_digest(mac, signature(data))
        ):
            raise HTTPException(403)

    routes = APIRouter(prefix="/api/v1", dependencies=[Depends(protect)])

    async def scope(request: Request) -> AsyncIterator[Scope]:
        async with request.app.state.unit_of_work() as tx:
            try:
                yield bind(tx)
            except Reused:
                await tx.commit()
                raise HTTPException(401) from None
            except Denied:
                raise HTTPException(401) from None

    async def limit(request: Request, identity: str = "") -> None:
        host = request.client.host if request.client else "unknown"
        async with request.app.state.unit_of_work() as tx:
            allowed = await throttle(tx.session, signature("network:" + host), 100)
            if allowed and identity:
                allowed = await throttle(tx.session, signature("account:" + identity), 12)
            await tx.commit()
        if not allowed:
            raise HTTPException(429, headers={"Retry-After": "600"})

    async def study_limit(request: Request, bucket: str) -> None:
        host = request.client.host if request.client else "unknown"
        async with request.app.state.unit_of_work() as tx:
            allowed = await throttle(tx.session, signature(bucket + host), 240)
            await tx.commit()
        if not allowed:
            raise HTTPException(429, headers={"Retry-After": "600"})

    async def practice_limit(request: Request) -> None:
        await study_limit(request, "practice:")

    async def progress_limit(request: Request) -> None:
        await study_limit(request, "progress:")

    def require(capability: str, roles: frozenset[str] | None = None) -> Callable[..., object]:
        async def actor(request: Request, s: Annotated[Scope, Depends(scope)]) -> Actor:
            auth = request.headers.get("authorization", "")
            if not auth.startswith("Bearer ") or len(auth) > 4096:
                raise HTTPException(401)
            current, _ = await s.auth.current(*crypto.read(auth[7:]))
            if not current.permits(capability) or (roles is not None and current.role not in roles):
                raise HTTPException(403)
            return current

        return actor

    def attach(response: Response, tokens: Tokens) -> dict[str, str | int]:
        response.set_cookie(
            refresh_cookie,
            tokens.refresh,
            httponly=True,
            secure=secure,
            samesite="strict",
            max_age=tokens.remaining,
        )
        return {
            "access_token": tokens.access,
            "token_type": "bearer",
            "expires_in": min(crypto.seconds, tokens.remaining),
        }

    @routes.get("/auth/context")
    async def context(response: Response) -> dict[str, str]:
        data = f"{int(time.time())}.{secrets.token_hex(24)}"
        token = data + "." + signature(data)
        response.set_cookie(
            csrf_cookie, token, max_age=900, httponly=True, secure=secure, samesite="strict"
        )
        return {"csrf_token": token}

    @routes.post("/auth/register", status_code=202)
    async def register(
        request: Request, body: Registration, s: Annotated[Scope, Depends(scope)]
    ) -> None:
        await limit(request, body.normalized())
        try:
            await s.auth.register(body.normalized(), body.password, body.locale)
            await s.tx.commit()
        except IntegrityError as exc:
            if getattr(exc.orig, "sqlstate", None) != "23505":
                raise
            await s.tx.rollback()

    @routes.post("/auth/resend", status_code=202)
    async def resend(request: Request, body: Resend, s: Annotated[Scope, Depends(scope)]) -> None:
        await limit(request, body.normalized())
        await s.auth.resend(body.normalized(), body.password)
        await s.tx.commit()

    @routes.post("/auth/recovery", status_code=202)
    async def recovery(
        request: Request, body: Address, s: Annotated[Scope, Depends(scope)]
    ) -> None:
        await limit(request, body.normalized())
        await s.auth.recover(body.normalized())
        await s.tx.commit()

    @routes.post("/auth/verify", status_code=204)
    async def verify(
        request: Request, body: TokenInput, s: Annotated[Scope, Depends(scope)]
    ) -> None:
        await limit(request)
        await s.auth.consume(body.token, None)
        await s.tx.commit()

    @routes.post("/auth/reset", status_code=204)
    async def reset(request: Request, body: Reset, s: Annotated[Scope, Depends(scope)]) -> None:
        await limit(request)
        await s.auth.consume(body.token, body.password)
        await s.tx.commit()

    @routes.post("/auth/session")
    async def login(
        request: Request, response: Response, body: Login, s: Annotated[Scope, Depends(scope)]
    ) -> dict[str, str | int]:
        await limit(request, body.normalized())
        tokens = await s.auth.login(body.normalized(), body.password, body.otp)
        await s.tx.commit()
        return attach(response, tokens)

    @routes.post("/auth/refresh")
    async def refresh(
        request: Request, response: Response, s: Annotated[Scope, Depends(scope)]
    ) -> dict[str, str | int]:
        await limit(request)
        tokens = await s.auth.refresh(request.cookies.get(refresh_cookie, ""))
        await s.tx.commit()
        return attach(response, tokens)

    @routes.get("/auth/sessions")
    async def sessions(
        s: Annotated[Scope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("sessions:manage"))],
    ) -> list[dict[str, str]]:
        return [
            {"id": str(sid), "created": created.isoformat()}
            for sid, created in await s.auth.sessions(actor.profile.id)
        ]

    @routes.delete("/auth/sessions/{sid}", status_code=204)
    async def revoke(
        sid: UUID,
        s: Annotated[Scope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("sessions:manage"))],
    ) -> None:
        await s.auth.revoke(actor.profile.id, sid)
        await s.tx.commit()

    @routes.delete("/auth/session", status_code=204)
    async def logout(
        response: Response,
        s: Annotated[Scope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("sessions:manage"))],
    ) -> None:
        await s.auth.revoke(actor.profile.id, actor.session_id)
        await s.tx.commit()
        response.delete_cookie(refresh_cookie, secure=secure, httponly=True, samesite="strict")

    @routes.get("/me")
    async def profile(
        response: Response, actor: Annotated[Actor, Depends(require("self:read"))]
    ) -> Profile:
        response.headers["ETag"] = f'"{actor.profile.version}"'
        return actor.profile

    @routes.patch("/me")
    async def edit(
        request: Request,
        response: Response,
        body: Preferences,
        s: Annotated[Scope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("self:edit"))],
    ) -> Profile:
        user = actor.profile
        if "if-match" not in request.headers:
            raise HTTPException(428)
        if request.headers["if-match"] != f'"{user.version}"':
            raise HTTPException(412)
        region = body.region if "region" in body.model_fields_set else user.region
        updated = await s.users.edit(user.id, body.locale or user.locale, region)
        await s.tx.commit()
        response.headers["ETag"] = f'"{updated.version}"'
        return updated

    async def deletion_limit(request: Request) -> None:
        bearer = request.headers.get("authorization", "")
        if not bearer.startswith("Bearer ") or len(bearer) > 4096:
            raise HTTPException(401)
        try:
            uid, _ = crypto.read(bearer[7:])
        except Denied:
            raise HTTPException(401) from None
        await limit(request, "delete:" + str(uid))

    @routes.delete("/me", status_code=202, dependencies=[Depends(deletion_limit)])
    async def close(
        request: Request,
        response: Response,
        body: Confirm,
        s: Annotated[Scope, Depends(scope)],
        actor: Annotated[Actor, Depends(require("self:delete"))],
    ) -> None:
        await guard_close(s.tx.session, actor)
        await s.auth.close(actor.profile.id, body.password, body.otp)
        await s.tx.commit()
        response.delete_cookie(refresh_cookie, secure=secure, httponly=True, samesite="strict")

    policy = Policy(
        settings.progress_min_sample,
        settings.progress_low,
        settings.progress_strong,
        settings.progress_gain,
    )
    routes.include_router(progress.router(scope, require("self:read"), progress_limit, policy))
    routes.include_router(examinations.router(scope, require("self:read"), practice_limit))
    routes.include_router(practice.router(scope, require, practice_limit))
    routes.include_router(staff.router(scope, require))
    routes.include_router(content.router(scope, require))
    return routes

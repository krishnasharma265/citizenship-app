import hmac
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pyotp

from citizenpath.modules.notifications.public import Notices
from citizenpath.modules.users.public import Accounts, Locale, Profile

from .crypto import Crypto, digest
from .ports import CredentialRecord, SessionRecord, Store
from .public import Actor, Denied, Reused, Tokens


class Auth:
    def __init__(self, db: Store, users: Accounts, notices: Notices, crypto: Crypto) -> None:
        self.db = db
        self.users = users
        self.notices = notices
        self.crypto = crypto

    async def invalidate_actions(self, uid: UUID) -> None:
        await self.notices.cancel(uid)
        await self.db.clear_actions(uid)

    async def send(self, profile: Profile, email: str, purpose: str) -> None:
        token = secrets.token_urlsafe(32)
        expiry = datetime.now(UTC) + timedelta(minutes=30 if purpose == "reset" else 1440)
        self.db.add_action(digest(token), profile.id, purpose, expiry)
        await self.notices.queue(
            profile.id, email, purpose, token, digest(token), expiry, profile.locale
        )

    async def register(self, email: str, password: str, locale: Locale) -> None:
        encoded = await self.crypto.hash(password)
        if await self.db.owner(email):
            return
        user = await self.users.create(locale)
        self.db.add_credential(user.id, email, encoded)
        await self.send(user, email, "verify")

    async def resend(self, email: str, password: str) -> None:
        uid = await self.db.owner(email)
        if uid and (user := await self.users.lock(uid)) and user.status == "pending":
            cred = await self.db.credential(uid)
            if cred and await self.crypto.matches(password, cred.password_hash):
                await self.invalidate_actions(uid)
                await self.send(user, email, "verify")
            return
        await self.crypto.hash(password)

    async def recover(self, email: str) -> None:
        uid = await self.db.owner(email)
        if uid and (user := await self.users.lock(uid)) and user.status in {"active", "pending"}:
            await self.invalidate_actions(uid)
            await self.send(user, email, "reset")

    async def consume(self, token: str, password: str | None) -> None:
        key = digest(token)
        uid = await self.db.action_owner(key)
        if not uid or not (user := await self.users.lock(uid)):
            raise Denied
        action = await self.db.action(key)
        cred = await self.db.credential(uid)
        if not action or not cred or action.expires <= datetime.now(UTC):
            raise Denied
        if password is None and action.purpose == "verify" and user.status == "pending":
            cred.verified_at = datetime.now(UTC)
            await self.users.transition(uid, "active")
        elif password and action.purpose == "reset" and user.status in {"pending", "active"}:
            if user.status == "pending":
                # The mailbox owner chooses a new password rather than activating
                # a password supplied by someone else during pre-registration.
                cred.verified_at = datetime.now(UTC)
                await self.users.transition(uid, "active")
            cred.password_hash = await self.crypto.hash(password)
            await self.db.revoke_all(uid)
        else:
            raise Denied
        await self.invalidate_actions(uid)

    async def check_password(self, cred: CredentialRecord, password: str, otp: str | None) -> None:
        if not await self.crypto.matches(password, cred.password_hash) or not cred.verified_at:
            raise Denied
        if cred.role != "learner" or cred.factor:
            if not cred.factor or not otp:
                raise Denied
            step = int(datetime.now(UTC).timestamp()) // 30
            expected = pyotp.TOTP(self.crypto.cipher.decrypt(cred.factor).decode()).generate_otp(
                step
            )
            if (cred.last_step or 0) >= step or not hmac.compare_digest(expected, otp):
                raise Denied
            cred.last_step = step

    async def login(self, email: str, password: str, otp: str | None) -> Tokens:
        uid = await self.db.owner(email)
        if not uid:
            await self.crypto.hash(password)
            raise Denied
        user = await self.users.lock(uid)
        cred = await self.db.credential(uid)
        if not user or not cred:
            raise Denied
        await self.check_password(cred, password, otp)
        if user.status != "active":
            raise Denied
        now = datetime.now(UTC)
        session = await self.db.open_session(
            uid, cred.role, now, now + timedelta(days=30), now + timedelta(days=7)
        )
        return self.issue(session)

    def issue(self, session: SessionRecord) -> Tokens:
        raw = secrets.token_urlsafe(48)
        self.db.add_refresh(digest(raw), session.id)
        remaining = int((session.expires - datetime.now(UTC)).total_seconds())
        return Tokens(self.crypto.issue(session.user_id, session.id), raw, remaining)

    async def current(self, uid: UUID, sid: UUID) -> tuple[Actor, SessionRecord]:
        profile = await self.users.lock(uid)
        session = await self.db.lock_session(sid)
        cred = await self.db.credential(uid)
        if (
            not profile
            or profile.status != "active"
            or not session
            or session.user_id != uid
            or session.revoked
            or not cred
            or not cred.verified_at
            or cred.role != session.role
            or min(session.expires, session.idle_until) <= datetime.now(UTC)
        ):
            raise Denied
        return Actor(profile, sid, cred.role), session

    async def refresh(self, raw: str) -> Tokens:
        key = digest(raw)
        pair = await self.db.family(key)
        if not pair:
            raise Denied
        _, session = await self.current(pair[0], pair[1])
        row = await self.db.lock_refresh(key)
        if not row:
            raise Denied
        if row.used:
            session.revoked = True
            raise Reused
        row.used = True
        session.idle_until = datetime.now(UTC) + timedelta(days=7)
        return self.issue(session)

    async def sessions(self, uid: UUID) -> list[tuple[UUID, datetime]]:
        return await self.db.sessions(uid)

    async def revoke(self, uid: UUID, sid: UUID) -> None:
        await self.db.revoke(uid, sid)

    async def close(self, uid: UUID, password: str, otp: str | None) -> None:
        cred = await self.db.credential(uid)
        if not cred:
            raise Denied
        await self.check_password(cred, password, otp)
        await self.users.transition(uid, "closing")
        await self.db.revoke_all(uid)
        await self.invalidate_actions(uid)

    async def erase(self, uid: UUID) -> None:
        await self.db.erase(uid)

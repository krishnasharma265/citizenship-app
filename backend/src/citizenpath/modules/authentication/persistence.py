from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import case, delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Action, Credential, Limit, Refresh, Session


async def throttle(db: AsyncSession, key: str, limit: int) -> bool:
    now = datetime.now(UTC)
    until = now + timedelta(minutes=10)
    expired = Limit.until <= now
    stmt = (
        insert(Limit)
        .values(bucket=key, hits=1, until=until)
        .on_conflict_do_update(
            index_elements=[Limit.bucket],
            set_={
                "hits": case((expired, 1), else_=Limit.hits + 1),
                "until": case((expired, until), else_=Limit.until),
            },
        )
        .returning(Limit.hits)
    )
    return (await db.execute(stmt)).scalar_one() <= limit


class PostgresStore:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def owner(self, email: str) -> UUID | None:
        return (
            await self.db.execute(select(Credential.user_id).where(Credential.email == email))
        ).scalar_one_or_none()

    async def credential(self, uid: UUID) -> Credential | None:
        return await self.db.get(Credential, uid)

    def add_credential(self, uid: UUID, email: str, encoded: str) -> None:
        self.db.add(Credential(user_id=uid, email=email, password_hash=encoded))

    async def action_owner(self, key: str) -> UUID | None:
        return (
            await self.db.execute(select(Action.user_id).where(Action.digest == key))
        ).scalar_one_or_none()

    async def action(self, key: str) -> Action | None:
        return await self.db.get(Action, key, with_for_update=True)

    def add_action(self, key: str, uid: UUID, purpose: str, expiry: datetime) -> None:
        self.db.add(Action(digest=key, user_id=uid, purpose=purpose, expires=expiry))

    async def clear_actions(self, uid: UUID) -> None:
        await self.db.execute(delete(Action).where(Action.user_id == uid))

    async def open_session(
        self, uid: UUID, role: str, now: datetime, expires: datetime, idle_until: datetime
    ) -> Session:
        session = Session(
            id=uuid4(), user_id=uid, role=role, created=now, expires=expires, idle_until=idle_until
        )
        self.db.add(session)
        await self.db.flush()
        return session

    async def lock_session(self, sid: UUID) -> Session | None:
        return await self.db.get(Session, sid, with_for_update=True, populate_existing=True)

    async def family(self, key: str) -> tuple[UUID, UUID] | None:
        pair = (
            await self.db.execute(
                select(Session.user_id, Session.id).join(Refresh).where(Refresh.digest == key)
            )
        ).one_or_none()

        return (pair[0], pair[1]) if pair else None

    async def lock_refresh(self, key: str) -> Refresh | None:
        return await self.db.get(Refresh, key, with_for_update=True)

    def add_refresh(self, key: str, sid: UUID) -> None:
        self.db.add(Refresh(digest=key, session_id=sid))

    async def sessions(self, uid: UUID) -> list[tuple[UUID, datetime]]:
        now = datetime.now(UTC)
        rows = await self.db.execute(
            select(Session.id, Session.created).where(
                Session.user_id == uid,
                Session.revoked.is_(False),
                Session.expires > now,
                Session.idle_until > now,
            )
        )
        return [(r[0], r[1]) for r in rows]

    async def revoke(self, uid: UUID, sid: UUID) -> None:
        await self.db.execute(
            update(Session).where(Session.user_id == uid, Session.id == sid).values(revoked=True)
        )

    async def revoke_all(self, uid: UUID) -> None:
        await self.db.execute(update(Session).where(Session.user_id == uid).values(revoked=True))

    async def erase(self, uid: UUID) -> None:
        for model in (Action, Session, Credential):
            await self.db.execute(delete(model).where(model.user_id == uid))


async def prune(db: AsyncSession) -> None:
    now = datetime.now(UTC)
    await db.execute(delete(Limit).where(Limit.until <= now))
    await db.execute(delete(Action).where(Action.expires <= now))
    await db.execute(delete(Session).where(Session.expires <= now))

"""Cross-module projections for staff. Writes use the authenticated unit of work."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import String, cast, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from citizenpath.modules.administration.management import Command, Data, record
from citizenpath.modules.administration.persistence import require
from citizenpath.modules.administration.public import Problem
from citizenpath.modules.authentication.models import Credential, Session
from citizenpath.modules.authentication.persistence import PostgresStore
from citizenpath.modules.authentication.public import Actor
from citizenpath.modules.authentication.service import Auth
from citizenpath.modules.users.persistence import Account, Users


async def guard_close(db: AsyncSession, actor: Actor) -> None:
    if actor.role != "administrator":
        return
    await db.execute(text("SELECT pg_advisory_xact_lock(417007)"))
    other = await db.scalar(
        select(Account.id)
        .join(Credential)
        .where(
            Account.id != actor.profile.id,
            Account.status == "active",
            Credential.role == "administrator",
            Credential.verified_at.is_not(None),
            Credential.factor.is_not(None),
        )
        .limit(1)
    )
    if not other:
        raise Problem("last_administrator")


async def fresh(db: AsyncSession, actor: Actor) -> None:
    created = await db.scalar(
        select(Session.created).where(
            Session.id == actor.session_id,
            Session.user_id == actor.profile.id,
            Session.revoked.is_(False),
        )
    )
    if not created or created < datetime.now(UTC) - timedelta(minutes=10):
        raise Problem("fresh_login_required", status=403)


async def accounts(
    db: AsyncSession,
    actor: Actor,
    search: str,
    status: str | None,
    role: str | None,
    verified: bool | None,
    offset: int,
    uid: UUID | None = None,
) -> Data:
    require(actor, "accounts:manage")
    stmt = select(
        Account.id,
        Account.status,
        Account.registered_at,
        Account.version,
        Account.closing_at,
        Credential.role,
        Credential.verified_at.is_not(None).label("verified"),
    ).join(Credential)
    if uid:
        stmt = stmt.where(Account.id == uid)
    if search:
        stmt = stmt.where(cast(Account.id, String).startswith(search.lower(), autoescape=True))
    if status:
        stmt = stmt.where(Account.status == status)
    if role:
        stmt = stmt.where(Credential.role == role)
    if verified is not None:
        stmt = stmt.where(Credential.verified_at.is_not(None) == verified)
    rows = (
        (
            await db.execute(
                stmt.order_by(Account.registered_at.desc().nulls_last(), Account.id)
                .offset(offset)
                .limit(21)
            )
        )
        .mappings()
        .all()
    )
    if not uid:
        return dict(items=[dict(r) for r in rows[:20]], more=len(rows) > 20)
    if not rows:
        raise Problem("not_found", status=404)
    now = datetime.now(UTC)
    sessions = (
        (
            await db.execute(
                select(Session.id, Session.created)
                .where(
                    Session.user_id == uid,
                    Session.revoked.is_(False),
                    Session.expires > now,
                    Session.idle_until > now,
                    Session.role == rows[0]["role"],
                )
                .order_by(Session.created.desc(), Session.id)
                .limit(51)
            )
        )
        .mappings()
        .all()
    )
    return dict(rows[0], sessions=[dict(r) for r in sessions[:50]], more=len(sessions) > 50)


async def manage(
    db: AsyncSession, auth: Auth, actor: Actor, uid: UUID, cmd: Command, request: UUID
) -> Data:
    require(actor, "accounts:manage")
    await fresh(db, actor)
    if (cmd.session is not None) != (cmd.action == "revoke") or (cmd.role is not None) != (
        cmd.action == "role"
    ):
        raise Problem("invalid_command", status=422)
    if (
        uid == actor.profile.id
        or await db.scalar(select(Credential.role).where(Credential.user_id == uid))
        == "administrator"
    ):
        raise Problem("protected_account", status=403)
    users = Users(db)
    store = PostgresStore(db)
    profile = await users.lock(uid)
    cred = await store.credential(uid)
    if not profile or not cred:
        raise Problem("not_found", status=404)
    if cred.role == "administrator":
        raise Problem("protected_account", status=403)
    if profile.version != cmd.version:
        raise Problem("stale_version", status=412)
    if profile.status != ("suspended" if cmd.action == "reactivate" else "active"):
        raise Problem("invalid_transition")
    previous = profile.status
    if cmd.action == "revoke":
        assert cmd.session
        session = await db.scalar(
            select(Session)
            .where(Session.id == cmd.session, Session.user_id == uid)
            .with_for_update()
        )
        now = datetime.now(UTC)
        if not session or session.revoked or min(session.expires, session.idle_until) <= now:
            raise Problem("not_found", status=404)
        await store.revoke(uid, cmd.session)
        outcome = "revoked"
    elif cmd.action == "role":
        if (
            not cmd.role
            or cred.role == "learner"
            or not cred.factor
            or not cred.verified_at
            or cred.role == cmd.role
        ):
            raise Problem("role_restricted", status=403)
        previous = cred.role
        cred.role = cmd.role
        row = await db.get(Account, uid)
        assert row
        row.version += 1
        outcome = cmd.role
    else:
        outcome = "suspended" if cmd.action == "suspend" else "active"
        await users.transition(uid, "suspended" if cmd.action == "suspend" else "active")
    if cmd.action != "revoke":
        await store.revoke_all(uid)
        await auth.invalidate_actions(uid)
    record(db, actor, request, cmd.action, str(uid), cmd.reason, outcome, previous)
    await db.flush()
    return dict(outcome=outcome)

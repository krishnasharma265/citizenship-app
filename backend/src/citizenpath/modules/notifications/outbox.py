import json
import logging
import secrets
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from cryptography.fernet import Fernet
from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from citizenpath.infrastructure.unit_of_work import UnitOfWork

from .models import Delivery
from .public import EmailProvider

type WorkFactory = Callable[[], AbstractAsyncContextManager[UnitOfWork]]


class Outbox:
    def __init__(self, db: AsyncSession, cipher: Fernet) -> None:
        self.db = db
        self.cipher = cipher

    async def queue(
        self,
        uid: UUID,
        address: str,
        purpose: str,
        token: str,
        digest: str,
        expires: datetime,
        locale: str,
    ) -> None:
        identity = uuid4()
        payload = json.dumps([str(identity), address, purpose, token, locale]).encode()
        self.db.add(
            Delivery(
                id=identity,
                user_id=uid,
                action_digest=digest,
                envelope=self.cipher.encrypt(payload),
                due=datetime.now(UTC),
                expires=expires,
            )
        )

    async def cancel(self, uid: UUID) -> None:
        await self.db.execute(
            update(Delivery)
            .where(Delivery.user_id == uid, Delivery.envelope.is_not(None))
            .values(state="cancelled", envelope=None, lease=None, lease_until=None)
        )

    async def erase(self, uid: UUID) -> None:
        await self.db.execute(delete(Delivery).where(Delivery.user_id == uid))


def finish(row: Delivery, state: str) -> None:
    row.state = state
    row.envelope = None
    row.lease = None
    row.lease_until = None


class Dispatcher:
    def __init__(
        self, work: WorkFactory, cipher: Fernet, provider: EmailProvider, origin: str
    ) -> None:
        self.work = work
        self.cipher = cipher
        self.provider = provider
        self.origin = origin

    async def purge_expired(self) -> None:
        now = datetime.now(UTC)
        async with self.work() as tx:
            await tx.session.execute(
                update(Delivery)
                .where(Delivery.expires <= now, Delivery.envelope.is_not(None))
                .values(state="expired", envelope=None, lease=None, lease_until=None)
            )
            await tx.session.execute(
                delete(Delivery).where(
                    Delivery.expires < now - timedelta(days=7), Delivery.envelope.is_(None)
                )
            )
            await tx.commit()

    async def claim(self) -> tuple[UUID, UUID] | None:
        now = datetime.now(UTC)
        async with self.work() as tx:
            row = await tx.session.scalar(
                select(Delivery)
                .where(
                    Delivery.envelope.is_not(None),
                    or_(
                        Delivery.expires <= now,
                        (Delivery.state == "pending") & (Delivery.due <= now),
                        (Delivery.state == "sending") & (Delivery.lease_until <= now),
                    ),
                )
                .order_by(Delivery.due)
                .limit(1)
                .with_for_update(skip_locked=True)
            )
            if not row:
                return None
            if row.expires <= now or row.attempts >= 5:
                finish(row, "expired" if row.expires <= now else "failed")
                await tx.commit()
                return None
            lease = uuid4()
            row.state = "sending"
            row.attempts += 1
            row.lease = lease
            row.lease_until = now + timedelta(minutes=2)
            await tx.commit()
            return row.id, lease

    async def deliver(self, identity: UUID, lease: UUID) -> None:
        async with self.work() as tx:
            row = await tx.session.get(Delivery, identity)
            if not row or row.lease != lease or not row.envelope or not row.lease_until:
                return
            if min(row.expires, row.lease_until) <= datetime.now(UTC):
                return
            envelope = row.envelope
        try:
            target, address, purpose, token, locale = json.loads(self.cipher.decrypt(envelope))
            if target != str(identity):
                raise ValueError("Invalid envelope")
            subject = {
                "verify": ("Verify email", "Confirmer votre adresse"),
                "reset": ("Reset password", "Réinitialiser le mot de passe"),
            }[purpose][locale == "fr"]
            await self.provider.send(
                identity, address, subject, f"{self.origin}/{purpose}#token={token}"
            )
            success = True
        except Exception:
            success = False
        async with self.work() as tx:
            row = await tx.session.get(Delivery, identity, with_for_update=True)
            if not row or row.lease != lease:
                return
            if success:
                finish(row, "sent")
            elif row.attempts >= 5:
                finish(row, "failed")
                logging.error('{"event":"delivery_failed"}')
            else:
                row.due = datetime.now(UTC) + timedelta(
                    seconds=5 * 2**row.attempts + secrets.randbelow(5)
                )
                row.state = "pending"
                row.lease = None
                row.lease_until = None
            await tx.commit()

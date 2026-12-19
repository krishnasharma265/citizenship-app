import asyncio
import logging
import signal
from functools import partial
from pathlib import Path

from citizenpath.bootstrap import bind, finalize_due
from citizenpath.infrastructure.database import create_engine, create_sessions
from citizenpath.infrastructure.unit_of_work import UnitOfWork, unit_of_work
from citizenpath.integrations.email import SMTP, DevelopmentEmail, MemoryEmail
from citizenpath.modules.authentication.crypto import Crypto
from citizenpath.modules.authentication.persistence import prune
from citizenpath.modules.notifications.outbox import Dispatcher, Outbox
from citizenpath.modules.notifications.public import EmailProvider
from citizenpath.modules.questions.practice import prune_guests
from citizenpath.modules.users.persistence import Users
from citizenpath.settings import Settings


def provider(settings: Settings, crypto: Crypto) -> EmailProvider:
    if settings.mail_mode == "testing":
        return MemoryEmail()
    if settings.mail_mode == "development":
        return DevelopmentEmail(Path("/tmp/citizenpath-mail"), crypto.cipher)
    if not settings.smtp_host or not settings.smtp_password or not settings.smtp_user:
        raise ValueError("Invalid SMTP configuration")
    return SMTP(
        settings.smtp_host,
        settings.smtp_port,
        settings.smtp_user,
        settings.smtp_password.get_secret_value(),
        settings.mail_sender,
    )


async def erase_one(tx: UnitOfWork, crypto: Crypto) -> bool:
    users = Users(tx.session)
    uid = await users.next_closing()
    if uid is None:
        return False
    await Outbox(tx.session, crypto.cipher).erase(uid)
    await bind(crypto, tx).auth.erase(uid)
    await users.erase(uid)
    await tx.commit()
    return True


async def run() -> None:
    settings = Settings()
    crypto = Crypto(settings)
    engine = create_engine(settings)
    work = partial(unit_of_work, create_sessions(engine))
    dispatcher = Dispatcher(work, crypto.cipher, provider(settings, crypto), settings.public_origin)
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)
    next_prune = 0.0
    try:
        while not stop.is_set():
            try:
                if loop.time() >= next_prune:
                    async with work() as tx:
                        await prune(tx.session)
                        await prune_guests(tx.session)
                        await tx.commit()
                    await dispatcher.purge_expired()
                    next_prune = loop.time() + 300
                async with work() as tx:
                    erased = await erase_one(tx, crypto)
                job = await dispatcher.claim()
                if job:
                    await dispatcher.deliver(*job)
                async with work() as tx:
                    finalized = await finalize_due(tx)
                if job or erased or finalized:
                    continue
            except Exception:
                logging.error('{"event":"worker_cycle_failed"}')
            try:
                await asyncio.wait_for(stop.wait(), timeout=2)
            except TimeoutError:
                pass
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(run())

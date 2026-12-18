import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from citizenpath.settings import Settings


class Base(DeclarativeBase):
    """Feature-owned mappings share this metadata with Alembic."""


def create_engine(settings: Settings) -> AsyncEngine:
    return create_async_engine(
        settings.database_url.get_secret_value(),
        pool_size=settings.pool_size,
        max_overflow=settings.max_overflow,
        pool_timeout=settings.pool_timeout,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"timeout": settings.connection_timeout},
    )


def create_sessions(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(
        engine, expire_on_commit=False, autobegin=False, close_resets_only=False
    )


async def is_ready(engine: AsyncEngine, budget: float) -> bool:
    try:
        async with asyncio.timeout(budget), engine.connect() as connection:
            return bool(await connection.scalar(text("SELECT 1")) == 1)
    except Exception:
        # Driver failures include authentication, DNS, pool exhaustion and timeouts.
        # Do not disclose driver exceptions or swallow task cancellation.
        return False

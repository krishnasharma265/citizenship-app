import asyncio

from alembic import context
from sqlalchemy import Connection
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from citizenpath.infrastructure.database import Base
from citizenpath.modules.administration import models as publication_models  # noqa: F401
from citizenpath.modules.authentication import models as auth_models  # noqa: F401
from citizenpath.modules.citizenship_guidance import models as guide_models  # noqa: F401
from citizenpath.modules.examinations import models as examination_models  # noqa: F401
from citizenpath.modules.learning import models as learning_models  # noqa: F401
from citizenpath.modules.legal_content import models as legal_models  # noqa: F401
from citizenpath.modules.notifications import models as notification_models  # noqa: F401
from citizenpath.modules.progress import models as progress_models  # noqa: F401
from citizenpath.modules.questions import models as question_models  # noqa: F401
from citizenpath.modules.users import persistence as user_models  # noqa: F401
from citizenpath.settings import DatabaseSettings

# Import each feature's mapping module here explicitly before reading metadata.
target_metadata = Base.metadata


def run(connection: Connection | None = None) -> None:
    context.configure(
        connection=connection,
        dialect_name="postgresql",
        target_metadata=target_metadata,
        compare_type=True,
        literal_binds=connection is None,
    )
    with context.begin_transaction():
        context.run_migrations()


async def online() -> None:
    settings = DatabaseSettings()
    engine = create_async_engine(
        settings.database_url.get_secret_value(),
        poolclass=NullPool,
        hide_parameters=True,
        connect_args={"timeout": settings.connection_timeout},
    )
    try:
        async with engine.connect() as connection:
            await connection.run_sync(run)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    run()
else:
    asyncio.run(online())

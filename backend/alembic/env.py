"""Run migrations with the dedicated migration connection when one is configured."""

from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import get_settings


def run() -> None:
    settings = get_settings()
    url = settings.migration_database_url or settings.database_url
    engine = create_engine(url, poolclass=pool.NullPool)
    with engine.begin() as connection:
        context.configure(connection=connection, target_metadata=None)
        with context.begin_transaction():
            # Two deployments must not migrate at the same time.
            connection.exec_driver_sql("SELECT pg_advisory_xact_lock(7305101)")
            context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("Offline migrations are not supported")
run()

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import text

import app.models  # noqa: F401
from app.core.db import Base, Database


def test_migrations_match_the_models(database: Database):
    with database.engine.connect() as connection:
        context = MigrationContext.configure(connection)
        assert compare_metadata(context, Base.metadata) == []


def test_row_level_security_is_enabled_without_policies(database: Database):
    with database.session() as session:
        open_tables = session.scalars(
            text(
                "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = 'public' AND c.relkind = 'r' AND NOT c.relrowsecurity"
            )
        ).all()
        policies = session.scalar(
            text("SELECT count(*) FROM pg_policies WHERE schemaname = 'public'")
        )
    assert open_tables == []
    assert policies == 0


def test_vector_extension_is_available(database: Database):
    with database.session() as session:
        assert session.scalar(text("SELECT '[1,0]'::vector <=> '[1,0]'::vector")) == 0


def test_downgrade_and_upgrade_round_trip(database: Database, alembic_config: Config):
    command.downgrade(alembic_config, "base")
    with database.session() as session:
        assert session.scalar(text("SELECT to_regclass('public.profiles')")) is None
    command.upgrade(alembic_config, "head")
    with database.session() as session:
        assert session.scalar(text("SELECT to_regclass('public.profiles')")) == "profiles"

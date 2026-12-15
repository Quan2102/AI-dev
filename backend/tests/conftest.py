"""Shared fixtures. Integration tests need PostgreSQL with pgvector.

Set DATABASE_URL to an isolated database whose name ends in "_test"; it is truncated freely.
"""

import os
from collections.abc import Iterator
from pathlib import Path

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://studyflow:studyflow@localhost:55432/studyflow_test"
)
os.environ["APP_ENV"] = "test"
os.environ["AI_PROVIDER"] = "mock"

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from app.core.config import Settings
from app.core.db import Base, Database

BACKEND = Path(__file__).parents[1]


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    return Config(str(BACKEND / "alembic.ini"))


@pytest.fixture(scope="session")
def migrated_database(alembic_config: Config) -> Iterator[Database]:
    url = Settings(_env_file=None).database_url
    assert url.rsplit("/", 1)[-1].endswith("_test"), "refusing to truncate a non-test database"
    command.upgrade(alembic_config, "head")
    database = Database(url)
    yield database
    database.dispose()


@pytest.fixture
def database(migrated_database: Database) -> Database:
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with migrated_database.session() as session:
        session.execute(text(f"TRUNCATE {tables} CASCADE"))
    return migrated_database

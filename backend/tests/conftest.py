"""Shared fixtures. Integration tests need PostgreSQL with pgvector.

Set DATABASE_URL to an isolated database whose name ends in "_test"; it is truncated freely.
"""

import os
import tempfile
from collections.abc import Iterator
from pathlib import Path

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://studyflow:studyflow@localhost:55432/studyflow_test"
)
os.environ["APP_ENV"] = "test"
os.environ["AI_PROVIDER"] = "mock"
os.environ["DEMO_DATA_DIR"] = tempfile.mkdtemp(prefix="studyflow-test-")

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import Settings
from app.core.container import Services
from app.core.db import Base, Database
from app.main import create_app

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


@pytest.fixture
def client(database: Database, tmp_path: Path) -> Iterator[TestClient]:
    """The real application with demo adapters. Tests run ingestion jobs explicitly."""
    settings = Settings(_env_file=None, demo_data_dir=str(tmp_path), public_api_url="")
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def services(client: TestClient) -> Services:
    return client.app.state.services

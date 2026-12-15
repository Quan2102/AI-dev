"""Shared fixtures. Integration tests need PostgreSQL with pgvector.

Set DATABASE_URL to an isolated database whose name ends in "_test"; it is truncated freely.
"""

import os
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://studyflow:studyflow@127.0.0.1:55432/studyflow_test"
)
os.environ["APP_ENV"] = "test"
os.environ["AI_PROVIDER"] = "mock"
os.environ["DEMO_DATA_DIR"] = tempfile.mkdtemp(prefix="studyflow-test-")

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import text

from app.core.config import Settings
from app.core.container import Services
from app.core.db import Base, Database
from app.core.errors import AppError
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


class User:
    """A signed-in client for one account."""

    def __init__(self, client: TestClient, email: str) -> None:
        identity = client.app.state.services.identity
        try:
            session = identity.sign_up(email, "test-password")
        except AppError:
            session = identity.sign_in(email, "test-password")
        self.email = email
        self.client = client
        self.headers = {"Authorization": f"Bearer {session.access_token}"}

    def request(self, method: str, path: str, **options: Any) -> Response:
        headers = {**self.headers, **options.pop("headers", {})}
        return self.client.request(method, f"/api/v1{path}", headers=headers, **options)

    def get(self, path: str, **options: Any) -> Response:
        return self.request("GET", path, **options)

    def post(self, path: str, **options: Any) -> Response:
        return self.request("POST", path, **options)

    def patch(self, path: str, **options: Any) -> Response:
        return self.request("PATCH", path, **options)

    def delete(self, path: str, **options: Any) -> Response:
        return self.request("DELETE", path, **options)


@pytest.fixture
def an(client: TestClient) -> User:
    user = User(client, "an@test.example")
    assert user.patch("/me", json={"consent": True}).status_code == 200
    return user


@pytest.fixture
def binh(client: TestClient) -> User:
    user = User(client, "binh@test.example")
    assert user.patch("/me", json={"consent": True}).status_code == 200
    return user

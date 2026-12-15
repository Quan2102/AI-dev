from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import Settings
from app.core.container import Services
from app.main import create_app


def test_ready_when_the_schema_is_current(client: TestClient):
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_not_ready_when_migrations_are_missing(client: TestClient, services: Services):
    with services.database.session() as session:
        session.execute(text("UPDATE alembic_version SET version_num = 'old'"))
    try:
        response = client.get("/health/ready")
        assert response.status_code == 503
        assert response.json()["code"] == "not_ready"
    finally:
        with services.database.session() as session:
            session.execute(
                text("UPDATE alembic_version SET version_num = :head"),
                {"head": services.schema_head},
            )


def test_not_ready_when_the_database_is_down():
    settings = Settings(
        _env_file=None, database_url="postgresql+psycopg://x:secret-pw@127.0.0.1:1/x_test"
    )
    with TestClient(create_app(settings)) as client:
        assert client.get("/health/live").status_code == 200
        response = client.get("/health/ready")
    assert response.status_code == 503
    assert "secret-pw" not in response.text


def test_demo_file_links_download_safely(client: TestClient, services: Services):
    services.storage.put("ws/abc", b"<script>alert(1)</script>", "text/plain")
    url = services.storage.signed_url("ws/abc", "bài.txt", "text/plain", expires_in=60)
    response = client.get(url)
    assert response.status_code == 200
    assert response.headers["content-disposition"].startswith("attachment")
    assert response.headers["content-security-policy"] == "sandbox; default-src 'none'"
    assert client.get("/demo/files/forged").status_code == 404

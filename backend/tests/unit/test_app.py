from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.errors import AppError
from app.main import create_app


def client_with_failures() -> TestClient:
    app = create_app()

    @app.get("/fail/app")
    def fail_app() -> None:
        raise AppError(429, "quota_exceeded", "Daily limit reached", retry_after=60)

    @app.get("/fail/http")
    def fail_http() -> None:
        raise HTTPException(404)

    @app.get("/fail/crash")
    def fail_crash() -> None:
        raise RuntimeError("secret detail")

    @app.get("/fail/validation")
    def fail_validation(count: int) -> int:
        return count

    return TestClient(app, raise_server_exceptions=False)


def test_live_reports_process_status():
    response = TestClient(create_app()).get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_app_errors_use_the_envelope_and_retry_after():
    response = client_with_failures().get("/fail/app")
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "60"
    body = response.json()
    assert body["code"] == "quota_exceeded"
    assert body["message"] == "Daily limit reached"
    assert body["request_id"] == response.headers["X-Request-ID"]


def test_framework_errors_use_the_envelope():
    client = client_with_failures()
    assert client.get("/missing").json()["code"] == "not_found"
    assert client.get("/fail/http").json()["code"] == "not_found"
    invalid = client.get("/fail/validation", params={"count": "x"})
    assert invalid.status_code == 422
    assert invalid.json()["code"] == "invalid_request"


def test_unexpected_errors_do_not_leak_details():
    response = client_with_failures().get("/fail/crash")
    assert response.status_code == 500
    assert response.json()["code"] == "internal_error"
    assert "secret detail" not in response.text
    assert response.headers["X-Request-ID"]


def test_caller_cannot_inject_a_request_id():
    client = TestClient(create_app())
    response = client.get("/health/live", headers={"X-Request-ID": "evil value"})
    assert response.headers["X-Request-ID"] != "evil value"


def test_api_responses_have_security_headers():
    headers = TestClient(create_app()).get("/health/live").headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["Cache-Control"] == "no-store"
    assert headers["Referrer-Policy"] == "no-referrer"


def test_cors_allows_only_the_configured_origin():
    client = TestClient(create_app())
    request = {"Access-Control-Request-Method": "GET"}
    allowed = client.options("/health/live", headers={"Origin": "http://localhost:3000", **request})
    denied = client.options("/health/live", headers={"Origin": "https://evil.test", **request})
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "access-control-allow-origin" not in denied.headers

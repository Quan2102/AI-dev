from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.adapters.ai.mock import MockAIProvider
from app.core.config import Settings
from app.main import create_app
from tests.conftest import User
from tests.unit.test_config import CLOUD


@pytest.mark.parametrize("header", [None, "", "Bearer", "Bearer forged", "Basic YTpi"])
def test_protected_routes_reject_bad_credentials(client: TestClient, header: str | None):
    headers = {} if header is None else {"Authorization": header}
    response = client.get("/api/v1/me", headers=headers)
    assert response.status_code == 401
    assert response.json()["code"] == "unauthenticated"
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_profile_starts_without_consent(client: TestClient):
    body = User(client, "new@test.example").get("/me").json()
    assert body["email"] == "new@test.example"
    assert body["locale"] == "vi"
    assert body["theme"] == "system"
    assert body["consent_at"] is None
    assert body["demo"] is True


def test_simultaneous_first_requests_create_one_profile(client: TestClient):
    user = User(client, "new@test.example")
    with ThreadPoolExecutor(8) as pool:
        responses = list(pool.map(lambda _: user.get("/me"), range(8)))
    assert {response.status_code for response in responses} == {200}
    assert len({response.json()["user_id"] for response in responses}) == 1


def test_preferences_are_saved_per_user(client: TestClient, an: User, binh: User):
    response = an.patch("/me", json={"locale": "en", "theme": "dark"})
    assert response.status_code == 200
    assert (an.get("/me").json()["locale"], an.get("/me").json()["theme"]) == ("en", "dark")
    assert binh.get("/me").json()["locale"] == "vi"
    assert an.patch("/me", json={"locale": "fr"}).status_code == 422
    assert an.patch("/me", json={"role": "admin"}).status_code == 422


def test_consent_can_be_given_and_withdrawn(an: User):
    first = an.get("/me").json()["consent_at"]
    assert first is not None
    assert an.patch("/me", json={"consent": True}).json()["consent_at"] == first
    assert an.patch("/me", json={"consent": False}).json()["consent_at"] is None


def test_demo_sign_up_sign_in_and_reset_over_http(client: TestClient):
    account = {"email": "New@Example.com", "password": "long-password"}
    created = client.post("/demo/auth/sign-up", json=account)
    assert created.status_code == 201
    assert client.post("/demo/auth/sign-up", json=account).status_code == 409
    token = created.json()["access_token"]
    assert client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"}).status_code == 200

    reset = client.post("/demo/auth/request-reset", json={"email": account["email"]}).json()
    changed = client.post(
        "/demo/auth/reset", json={"token": reset["reset_token"], "password": "another-password"}
    )
    assert changed.status_code == 204
    assert client.post("/demo/auth/sign-in", json=account).status_code == 401
    account["password"] = "another-password"
    assert client.post("/demo/auth/sign-in", json=account).status_code == 200


@pytest.mark.parametrize(
    "account",
    [
        {"email": "not-an-email", "password": "long-password"},
        {"email": "a@example.com", "password": "short"},
        {"email": "a@example.com", "password": "x" * 200},
    ],
)
def test_demo_sign_up_validates_input(client: TestClient, account: dict[str, str]):
    response = client.post("/demo/auth/sign-up", json=account)
    assert response.status_code == 422
    assert account["password"] not in response.text


def test_password_guessing_is_limited(client: TestClient):
    account = {"email": "an@example.com", "password": "wrong-password"}
    statuses = [client.post("/demo/auth/sign-in", json=account).status_code for _ in range(12)]
    assert statuses[0] == 401
    assert statuses[-1] == 429
    limited = client.post("/demo/auth/sign-in", json=account)
    assert int(limited.headers["Retry-After"]) >= 1


def test_live_configuration_has_no_demo_routes(monkeypatch: pytest.MonkeyPatch):
    # The Gemini adapter arrives in step 17; which AI is used does not affect the routes.
    monkeypatch.setattr("app.core.container.build_ai", lambda settings: MockAIProvider())
    paths = create_app(Settings(_env_file=None, **CLOUD)).openapi()["paths"]
    assert "/api/v1/me" in paths
    assert not [path for path in paths if path.startswith("/demo")]

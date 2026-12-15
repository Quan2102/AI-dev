import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.adapters.auth import DemoIdentityService, SupabaseIdentity
from app.core.errors import AppError, install_error_handlers

ISSUER = "https://project.supabase.co/auth/v1"
KEY = ec.generate_private_key(ec.SECP256R1())
OTHER_KEY = ec.generate_private_key(ec.SECP256R1())


@pytest.fixture
def supabase() -> SupabaseIdentity:
    return SupabaseIdentity(
        url="https://project.supabase.co",
        service_key="service",
        issuer=ISSUER,
        audience="authenticated",
        resolve_key=lambda token: KEY.public_key(),
    )


def supabase_token(key: object = KEY, algorithm: str = "ES256", **changes: object) -> str:
    claims = {
        "sub": str(uuid.uuid4()),
        "email": "a@example.com",
        "iss": ISSUER,
        "aud": "authenticated",
        "exp": datetime.now(UTC) + timedelta(minutes=5),
        **changes,
    }
    claims = {name: value for name, value in claims.items() if value is not None}
    return jwt.encode(claims, key, algorithm=algorithm)


def test_supabase_accepts_a_valid_token(supabase: SupabaseIdentity):
    user_id = uuid.uuid4()
    assert supabase.verify(supabase_token(sub=str(user_id))).user_id == user_id


@pytest.mark.parametrize(
    "token",
    [
        "not-a-token",
        supabase_token(key=OTHER_KEY),
        supabase_token(iss="https://evil.example.com"),
        supabase_token(aud="anon"),
        supabase_token(exp=datetime.now(UTC) - timedelta(minutes=2)),
        supabase_token(exp=None),
        supabase_token(sub=None),
        supabase_token(sub="not-a-uuid"),
        supabase_token(key="x" * 32, algorithm="HS256"),
        supabase_token(key=None, algorithm="none"),
    ],
    ids=[
        "garbage",
        "signature",
        "issuer",
        "audience",
        "expired",
        "no-exp",
        "no-sub",
        "bad-sub",
        "hs256",
        "unsigned",
    ],
)
def test_supabase_rejects_invalid_tokens(supabase: SupabaseIdentity, token: str):
    with pytest.raises(AppError) as caught:
        supabase.verify(token)
    assert caught.value.status == 401


@pytest.mark.parametrize(
    ("token", "reason"),
    [
        (supabase_token(iss="https://evil.example.com"), "issuer"),
        (supabase_token(aud="anon"), "audience"),
        (supabase_token(exp=datetime.now(UTC) - timedelta(minutes=2)), "expired"),
        (supabase_token(key=OTHER_KEY), "signature"),
        ("not-a-token", "malformed"),
    ],
)
def test_a_rejected_token_names_the_failed_check(
    supabase: SupabaseIdentity, token: str, reason: str
):
    """Without it a wrong cloud setting looks the same as an expired session."""
    app = FastAPI()
    install_error_handlers(app)
    app.get("/")(lambda: supabase.verify(token))
    response = TestClient(app).get("/")
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == (
        f'Bearer error="invalid_token", error_description="{reason}"'
    )
    assert "evil" not in response.text


def test_an_unknown_signing_key_is_named():
    def unknown(token: str) -> object:
        raise jwt.PyJWKClientError("no such key")

    identity = SupabaseIdentity("https://p.supabase.co", "s", ISSUER, "authenticated", unknown)
    with pytest.raises(AppError) as caught:
        identity.verify(supabase_token())
    assert caught.value.reason == "signing key"


@pytest.fixture
def demo(tmp_path: Path) -> DemoIdentityService:
    return DemoIdentityService(tmp_path, signing_key="k" * 32)


def test_demo_sign_up_sign_in_and_verify(demo: DemoIdentityService):
    created = demo.sign_up("New@Example.com", "long-password")
    signed_in = demo.sign_in("new@example.com", "long-password")
    assert demo.verify(created.access_token).user_id == demo.verify(signed_in.access_token).user_id


def test_demo_seeds_two_synthetic_accounts(demo: DemoIdentityService):
    users = {
        demo.verify(demo.sign_in(email, "studyflow-demo").access_token).user_id
        for email in ("an@example.com", "binh@example.com")
    }
    assert len(users) == 2


def test_demo_rejects_duplicates_and_wrong_passwords(demo: DemoIdentityService):
    demo.sign_up("new@example.com", "long-password")
    with pytest.raises(AppError) as duplicate:
        demo.sign_up("NEW@example.com", "other-password")
    assert duplicate.value.code == "email_taken"
    codes = set()
    for email, password in (("new@example.com", "wrong"), ("nobody@example.com", "wrong")):
        with pytest.raises(AppError) as caught:
            demo.sign_in(email, password)
        codes.add((caught.value.status, caught.value.code, caught.value.message))
    assert codes == {(401, "invalid_credentials", "Email or password is incorrect")}


def test_demo_accounts_survive_a_restart(demo: DemoIdentityService, tmp_path: Path):
    token = demo.sign_up("new@example.com", "long-password").access_token
    restarted = DemoIdentityService(tmp_path, signing_key="k" * 32)
    assert restarted.verify(token).email == "new@example.com"
    assert "long-password" not in (tmp_path / "accounts.json").read_text()


def test_demo_reset_is_single_use_and_ends_old_sessions(demo: DemoIdentityService):
    old = demo.sign_up("new@example.com", "long-password").access_token
    reset = demo.request_reset("new@example.com")
    assert reset is not None
    demo.reset_password(reset, "another-password")
    assert demo.sign_in("new@example.com", "another-password")
    with pytest.raises(AppError):
        demo.verify(old)
    with pytest.raises(AppError):
        demo.reset_password(reset, "third-password")
    assert demo.request_reset("nobody@example.com") is None


def test_demo_token_kinds_are_not_interchangeable(demo: DemoIdentityService):
    session = demo.sign_up("new@example.com", "long-password").access_token
    reset = demo.request_reset("new@example.com")
    with pytest.raises(AppError):
        demo.reset_password(session, "another-password")
    with pytest.raises(AppError):
        demo.verify(reset)


def test_demo_deleted_account_cannot_be_used(demo: DemoIdentityService):
    token = demo.sign_up("new@example.com", "long-password").access_token
    demo.delete_user(demo.verify(token).user_id)
    with pytest.raises(AppError):
        demo.verify(token)

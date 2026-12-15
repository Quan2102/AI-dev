"""Identity: verify bearer tokens and delete accounts.

`SupabaseIdentity` is the cloud adapter. `DemoIdentityService` is for local and CI use only.
"""

import hashlib
import hmac
import json
import os
import secrets
import threading
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Protocol

import httpx
import jwt

from app.core.errors import AppError


@dataclass(frozen=True)
class Identity:
    user_id: uuid.UUID
    email: str


class IdentityProvider(Protocol):
    def verify(self, token: str) -> Identity:
        """Return the caller's identity or raise a 401 AppError."""

    def delete_user(self, user_id: uuid.UUID) -> None:
        """Remove the account. Deleting a missing account succeeds."""


def invalid_token(reason: str | None = None) -> AppError:
    return AppError(401, "unauthenticated", "Sign in again", reason=reason)


REJECTIONS = (
    (jwt.InvalidIssuerError, "issuer"),
    (jwt.InvalidAudienceError, "audience"),
    (jwt.ExpiredSignatureError, "expired"),
    (jwt.InvalidSignatureError, "signature"),
    (jwt.PyJWKClientError, "signing key"),
)


def _rejection(error: jwt.PyJWTError) -> str:
    return next((reason for kind, reason in REJECTIONS if isinstance(error, kind)), "malformed")


def _identity(claims: dict[str, Any]) -> Identity:
    try:
        return Identity(uuid.UUID(claims["sub"]), claims.get("email") or "")
    except (KeyError, ValueError, TypeError, AttributeError):
        raise invalid_token() from None


class SupabaseIdentity:
    """Verify Supabase access tokens against the project's published signing keys.

    Asymmetric algorithms only. A project still on the legacy shared secret must
    migrate to signing keys, so the API never holds a key that can mint tokens.
    """

    ALGORITHMS = ("ES256", "RS256")

    def __init__(
        self,
        url: str,
        service_key: str,
        issuer: str,
        audience: str,
        resolve_key: Callable[[str], Any] | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._issuer = issuer
        self._audience = audience
        self._resolve_key = resolve_key or self._jwks_resolver(issuer)
        self._http = httpx.Client(
            base_url=url.rstrip("/"),
            headers={"Authorization": f"Bearer {service_key}", "apikey": service_key},
            timeout=15,
            transport=transport,
        )

    @staticmethod
    def _jwks_resolver(issuer: str) -> Callable[[str], Any]:
        client = jwt.PyJWKClient(f"{issuer.rstrip('/')}/.well-known/jwks.json", timeout=10)
        return lambda token: client.get_signing_key_from_jwt(token).key

    def verify(self, token: str) -> Identity:
        try:
            claims = jwt.decode(
                token,
                self._resolve_key(token),
                algorithms=list(self.ALGORITHMS),
                audience=self._audience,
                issuer=self._issuer,
                leeway=10,
                options={"require": ["exp", "sub", "aud", "iss"]},
            )
        except jwt.PyJWKClientConnectionError:
            raise AppError(
                503, "auth_unavailable", "Sign-in service is unavailable", retry_after=10
            ) from None
        except jwt.PyJWTError as error:
            raise invalid_token(_rejection(error)) from None
        return _identity(claims)

    def delete_user(self, user_id: uuid.UUID) -> None:
        try:
            response = self._http.delete(f"/auth/v1/admin/users/{user_id}")
        except httpx.HTTPError:
            response = None
        if response is None or (response.status_code >= 400 and response.status_code != 404):
            raise AppError(503, "auth_unavailable", "The account could not be removed. Try again.")


@dataclass(frozen=True)
class Session:
    access_token: str
    expires_at: datetime


class DemoIdentityService:
    """Synthetic accounts in a local JSON file. Never used by a live environment."""

    ISSUER = "studyflow-demo"
    SESSION = "authenticated"
    RESET = "password-reset"
    SEED_PASSWORD = "studyflow-demo"  # noqa: S105 - public demo password, shown on the login page
    SEED_EMAILS = ("an@example.com", "binh@example.com")

    def __init__(self, data_dir: Path, signing_key: str) -> None:
        self._path = data_dir / "accounts.json"
        self._key = signing_key
        self._lock = threading.Lock()
        data_dir.mkdir(parents=True, exist_ok=True)
        with self._lock:
            if not self._path.exists():
                self._write(
                    {
                        email: self._account(
                            self.SEED_PASSWORD, uuid.uuid5(uuid.NAMESPACE_DNS, email)
                        )
                        for email in self.SEED_EMAILS
                    }
                )

    @staticmethod
    def _hash(password: str, salt: str) -> str:
        return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()

    def _account(self, password: str, user_id: uuid.UUID) -> dict[str, Any]:
        salt = secrets.token_hex(16)
        # "version" changes with the password, which ends older sessions and reset links.
        return {
            "id": str(user_id),
            "salt": salt,
            "hash": self._hash(password, salt),
            "version": secrets.token_hex(8),
        }

    def _read(self) -> dict[str, dict[str, Any]]:
        return json.loads(self._path.read_text(encoding="utf-8"))

    def _write(self, accounts: dict[str, dict[str, Any]]) -> None:
        temporary = self._path.with_suffix(".tmp")
        temporary.write_text(json.dumps(accounts), encoding="utf-8")
        os.replace(temporary, self._path)

    def _issue(self, email: str, account: dict[str, Any], audience: str, life: timedelta) -> str:
        return jwt.encode(
            {
                "sub": account["id"],
                "email": email,
                "ver": account["version"],
                "iss": self.ISSUER,
                "aud": audience,
                "exp": datetime.now(UTC) + life,
            },
            self._key,
            algorithm="HS256",
        )

    def _session(self, email: str, account: dict[str, Any]) -> Session:
        life = timedelta(hours=8)
        token = self._issue(email, account, self.SESSION, life)
        return Session(token, datetime.now(UTC) + life)

    def _decode(self, token: str, audience: str) -> dict[str, Any]:
        try:
            claims = jwt.decode(
                token,
                self._key,
                algorithms=["HS256"],
                audience=audience,
                issuer=self.ISSUER,
                options={"require": ["exp", "sub", "aud", "iss"]},
            )
        except jwt.PyJWTError:
            raise invalid_token() from None
        account = self._read().get(claims.get("email", ""))
        if not account or account["id"] != claims["sub"] or account["version"] != claims["ver"]:
            raise invalid_token()
        return claims

    def sign_up(self, email: str, password: str) -> Session:
        email = email.strip().lower()
        with self._lock:
            accounts = self._read()
            if email in accounts:
                raise AppError(409, "email_taken", "This email already has an account")
            accounts[email] = self._account(password, uuid.uuid4())
            self._write(accounts)
        return self._session(email, accounts[email])

    def sign_in(self, email: str, password: str) -> Session:
        email = email.strip().lower()
        account = self._read().get(email)
        # Hash even for an unknown email so timing does not reveal which accounts exist.
        actual = self._hash(password, account["salt"] if account else "00" * 16)
        if not account or not hmac.compare_digest(actual, account["hash"]):
            raise AppError(401, "invalid_credentials", "Email or password is incorrect")
        return self._session(email, account)

    def request_reset(self, email: str) -> str | None:
        email = email.strip().lower()
        account = self._read().get(email)
        if not account:
            return None
        return self._issue(email, account, self.RESET, timedelta(minutes=15))

    def reset_password(self, token: str, password: str) -> None:
        email = self._decode(token, self.RESET)["email"]
        with self._lock:
            accounts = self._read()
            accounts[email] = self._account(password, uuid.UUID(accounts[email]["id"]))
            self._write(accounts)

    def verify(self, token: str) -> Identity:
        return _identity(self._decode(token, self.SESSION))

    def delete_user(self, user_id: uuid.UUID) -> None:
        with self._lock:
            accounts = self._read()
            self._write({e: a for e, a in accounts.items() if a["id"] != str(user_id)})

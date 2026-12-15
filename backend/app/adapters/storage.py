"""Private object storage with short-lived signed links."""

import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Protocol
from urllib.parse import quote

import httpx
import jwt

from app.core.errors import AppError, not_found

SAFE_KEY = re.compile(r"[A-Za-z0-9_-]+(/[A-Za-z0-9_-]+)*")


class ObjectStorage(Protocol):
    def put(self, key: str, data: bytes, mime: str) -> None: ...

    def get(self, key: str) -> bytes: ...

    def delete(self, key: str) -> None:
        """Deleting a missing object succeeds, so a failed cleanup can be retried."""

    def signed_url(self, key: str, filename: str, mime: str, expires_in: int) -> str: ...


def check_key(key: str) -> str:
    if not SAFE_KEY.fullmatch(key):
        raise ValueError("unsafe object key")
    return key


def file_missing() -> AppError:
    return AppError(404, "file_missing", "The stored file no longer exists")


def unavailable() -> AppError:
    return AppError(503, "storage_unavailable", "File storage is unavailable", retry_after=10)


@dataclass(frozen=True)
class FileLink:
    key: str
    filename: str
    mime: str


class LocalStorage:
    """Files in a private demo volume, opened only through a signed link."""

    AUDIENCE = "studyflow-demo-file"

    def __init__(self, data_dir: Path, signing_key: str, public_url: str) -> None:
        self._root = data_dir / "files"
        self._root.mkdir(parents=True, exist_ok=True)
        self._key = signing_key
        self._public_url = public_url.rstrip("/")

    def put(self, key: str, data: bytes, mime: str) -> None:
        path = self._root / check_key(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".part")
        temporary.write_bytes(data)
        os.replace(temporary, path)

    def get(self, key: str) -> bytes:
        try:
            return (self._root / check_key(key)).read_bytes()
        except FileNotFoundError:
            raise file_missing() from None

    def delete(self, key: str) -> None:
        (self._root / check_key(key)).unlink(missing_ok=True)

    def signed_url(self, key: str, filename: str, mime: str, expires_in: int) -> str:
        claims = {
            "key": check_key(key),
            "filename": filename,
            "mime": mime,
            "aud": self.AUDIENCE,
            "exp": datetime.now(UTC) + timedelta(seconds=expires_in),
        }
        token = jwt.encode(claims, self._key, algorithm="HS256")
        return f"{self._public_url}/demo/files/{token}"

    def open_link(self, token: str) -> FileLink:
        try:
            claims = jwt.decode(
                token,
                self._key,
                algorithms=["HS256"],
                audience=self.AUDIENCE,
                options={"require": ["exp"]},
            )
        except jwt.PyJWTError:
            raise not_found() from None
        return FileLink(claims["key"], claims["filename"], claims["mime"])


class SupabaseStorage:
    """Private Supabase bucket. The service key stays in the backend."""

    def __init__(
        self,
        url: str,
        service_key: str,
        bucket: str,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._base = f"{url.rstrip('/')}/storage/v1"
        self._bucket = bucket
        self._http = httpx.Client(
            headers={"Authorization": f"Bearer {service_key}", "apikey": service_key},
            timeout=30,
            transport=transport,
        )

    def _send(self, method: str, path: str, **options: object) -> httpx.Response:
        try:
            response = self._http.request(method, f"{self._base}{path}", **options)
        except httpx.HTTPError:
            raise unavailable() from None
        # Supabase reports a missing object as 404, or as 400 with "not_found" in the body.
        if response.status_code == 404 or (
            response.status_code == 400 and "not_found" in response.text
        ):
            raise file_missing()
        if response.status_code >= 400:
            raise unavailable()
        return response

    def put(self, key: str, data: bytes, mime: str) -> None:
        self._send(
            "POST",
            f"/object/{self._bucket}/{check_key(key)}",
            content=data,
            headers={"Content-Type": mime, "x-upsert": "true"},
        )

    def get(self, key: str) -> bytes:
        return self._send("GET", f"/object/{self._bucket}/{check_key(key)}").content

    def delete(self, key: str) -> None:
        self._send("DELETE", f"/object/{self._bucket}", json={"prefixes": [check_key(key)]})

    def signed_url(self, key: str, filename: str, mime: str, expires_in: int) -> str:
        response = self._send(
            "POST",
            f"/object/sign/{self._bucket}/{check_key(key)}",
            json={"expiresIn": expires_in},
        )
        return f"{self._base}{response.json()['signedURL']}&download={quote(filename)}"

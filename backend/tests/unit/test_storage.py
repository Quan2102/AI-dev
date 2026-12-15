import json
from pathlib import Path

import httpx
import pytest

from app.adapters.storage import LocalStorage, SupabaseStorage
from app.core.errors import AppError


@pytest.fixture
def local(tmp_path: Path) -> LocalStorage:
    return LocalStorage(tmp_path, signing_key="k" * 32, public_url="http://api.test")


def test_local_round_trip_and_idempotent_delete(local: LocalStorage):
    local.put("ws/abc", b"data", "text/plain")
    assert local.get("ws/abc") == b"data"
    local.delete("ws/abc")
    local.delete("ws/abc")
    with pytest.raises(AppError) as caught:
        local.get("ws/abc")
    assert caught.value.code == "file_missing"


@pytest.mark.parametrize("key", ["../secret", "/etc/passwd", "a/../../b", "a\\b", ""])
def test_local_rejects_unsafe_keys(local: LocalStorage, key: str):
    with pytest.raises(ValueError, match="object key"):
        local.put(key, b"data", "text/plain")


def test_local_links_are_signed_and_expire(local: LocalStorage):
    local.put("ws/abc", b"data", "application/pdf")
    url = local.signed_url("ws/abc", "bài giảng.pdf", "application/pdf", expires_in=60)
    assert url.startswith("http://api.test/demo/files/")
    token = url.rsplit("/", 1)[-1]
    assert local.open_link(token).filename == "bài giảng.pdf"
    with pytest.raises(AppError):
        local.open_link(token[:-4] + "AAAA")
    expired = local.signed_url("ws/abc", "a.pdf", "application/pdf", expires_in=-1)
    with pytest.raises(AppError):
        local.open_link(expired.rsplit("/", 1)[-1])


def test_supabase_requests_use_the_private_bucket():
    calls: list[tuple[str, str]] = []

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        assert request.headers["Authorization"] == "Bearer service"
        if "/sign/" in request.url.path:
            assert json.loads(request.content) == {"expiresIn": 300}
            return httpx.Response(200, json={"signedURL": "/object/sign/docs/ws/abc?token=t"})
        return httpx.Response(200, content=b"data")

    storage = SupabaseStorage(
        "https://p.supabase.co", "service", "docs", transport=httpx.MockTransport(handle)
    )
    storage.put("ws/abc", b"data", "text/plain")
    assert storage.get("ws/abc") == b"data"
    storage.delete("ws/abc")
    url = storage.signed_url("ws/abc", "a b.txt", "text/plain", expires_in=300)
    assert url == (
        "https://p.supabase.co/storage/v1/object/sign/docs/ws/abc?token=t&download=a%20b.txt"
    )
    assert calls == [
        ("POST", "/storage/v1/object/docs/ws/abc"),
        ("GET", "/storage/v1/object/docs/ws/abc"),
        ("DELETE", "/storage/v1/object/docs"),
        ("POST", "/storage/v1/object/sign/docs/ws/abc"),
    ]


@pytest.mark.parametrize("status", [500, 503, 429])
def test_supabase_failures_are_retryable(status: int):
    storage = SupabaseStorage(
        "https://p.supabase.co",
        "service",
        "docs",
        transport=httpx.MockTransport(lambda request: httpx.Response(status)),
    )
    with pytest.raises(AppError) as caught:
        storage.get("ws/abc")
    assert (caught.value.status, caught.value.code) == (503, "storage_unavailable")

"""Routes for the demo adapters, outside the /api/v1 contract and absent from live environments."""

from urllib.parse import quote

from fastapi import APIRouter, Response

from app.adapters.storage import LocalStorage


def build_demo_file_router(storage: LocalStorage) -> APIRouter:
    router = APIRouter(prefix="/demo/files", tags=["demo"])

    @router.get("/{token}", include_in_schema=False)
    def open_file(token: str) -> Response:
        link = storage.open_link(token)
        # Only PDF opens in the browser. Everything else downloads.
        disposition = "inline" if link.mime == "application/pdf" else "attachment"
        return Response(
            storage.get(link.key),
            media_type=link.mime,
            headers={
                "Content-Disposition": content_disposition(disposition, link.filename),
                "Content-Security-Policy": "sandbox; default-src 'none'",
            },
        )

    return router


def content_disposition(kind: str, filename: str) -> str:
    return f"{kind}; filename*=UTF-8''{quote(filename, safe='')}"

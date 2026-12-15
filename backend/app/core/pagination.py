"""Keyset pagination: newest first, stable when rows are added between pages."""

import base64
import binascii
from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import Query
from pydantic import BaseModel
from sqlalchemy import Select, tuple_
from sqlalchemy.orm import Session

from app.core.errors import AppError

Cursor = Annotated[str | None, Query(max_length=200)]
Limit = Annotated[int, Query(ge=1, le=50)]


class Page[Item](BaseModel):
    items: list[Item]
    next_cursor: str | None


def _encode(created_at: datetime, row_id: UUID) -> str:
    return base64.urlsafe_b64encode(f"{created_at.isoformat()}|{row_id}".encode()).decode()


def _decode(cursor: str) -> tuple[datetime, UUID]:
    try:
        moment, row_id = base64.urlsafe_b64decode(cursor.encode()).decode().split("|")
        parsed = datetime.fromisoformat(moment)
        if parsed.tzinfo is None:
            raise ValueError("naive timestamp")
        return parsed, UUID(row_id)
    except (ValueError, binascii.Error):
        raise AppError(422, "invalid_request", "Invalid: query.cursor") from None


def paginate[Row](
    session: Session, query: Select[tuple[Row]], model: Any, cursor: str | None, limit: int
) -> tuple[list[Row], str | None]:
    """`model` provides the `created_at` and `id` columns that define the order."""
    if cursor:
        query = query.where(tuple_(model.created_at, model.id) < _decode(cursor))
    query = query.order_by(model.created_at.desc(), model.id.desc()).limit(limit + 1)
    rows = list(session.scalars(query))
    if len(rows) <= limit:
        return rows, None
    last = rows[limit - 1]
    return rows[:limit], _encode(last.created_at, last.id)

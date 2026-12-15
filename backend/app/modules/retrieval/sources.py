"""Keep generated content consistent with the passages it cites."""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import Chunk, Document


def lock_sources(session: Session, chunk_ids: Collection[UUID]) -> None:
    """Hold the cited documents until commit, or fail when one changed during generation."""
    wanted = set(chunk_ids)
    if not wanted:
        return
    document_ids = select(Chunk.document_id).where(Chunk.id.in_(wanted))
    session.execute(
        select(Document.id).where(Document.id.in_(document_ids)).with_for_update(read=True)
    )
    alive = session.scalar(
        select(func.count())
        .select_from(Chunk)
        .join(Document)
        .where(Chunk.id.in_(wanted), Document.status == "ready")
    )
    if alive != len(wanted):
        raise AppError(409, "source_changed", "A source changed while the answer was generated")

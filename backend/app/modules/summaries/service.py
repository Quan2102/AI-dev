"""Summaries in which every point cites a passage of the document."""

from collections.abc import Iterator
from dataclasses import dataclass
from functools import partial
from typing import Literal
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.adapters.ai.base import InvalidAIOutput, Passage, SectionDraft
from app.core.container import Services
from app.core.errors import AppError, not_found
from app.models import Chunk, Document, Summary, SummarySource
from app.modules.auth.service import require_consent
from app.modules.chat.grounding import clean_statement
from app.modules.documents.service import owned_document
from app.modules.generation import generate
from app.modules.retrieval.sources import lock_sources
from app.modules.usage.service import Replay, begin_or_replay

Mode = Literal["quick", "detailed", "key_concepts", "exam_review"]

# The upload limit of 100,000 characters fits in about three batches.
BATCH_WORDS = 12_000
MAX_ROUNDS = 3


@dataclass(frozen=True)
class Note:
    """Text to summarize, with the passages that support it."""

    heading: str | None
    text: str
    chunk_ids: tuple[UUID, ...]


def batches(notes: list[Note]) -> Iterator[list[Note]]:
    batch: list[Note] = []
    size = 0
    for note in notes:
        length = len(note.text.split())
        if batch and size + length > BATCH_WORDS:
            yield batch
            batch, size = [], 0
        batch.append(note)
        size += length
    if batch:
        yield batch


def supported(batch: list[Note], drafts: list[SectionDraft]) -> list[Note]:
    """Keep the points that cite something in the batch, with their original passages."""
    notes = []
    for draft in drafts:
        for statement in draft.statements:
            text = clean_statement(statement.text)
            sources = [batch[n - 1] for n in statement.sources if 1 <= n <= len(batch)]
            if text and sources:
                ids = dict.fromkeys(chunk_id for note in sources for chunk_id in note.chunk_ids)
                notes.append(Note(draft.heading.strip() or None, text, tuple(ids)))
    if not notes:
        raise InvalidAIOutput("no supported point")
    return notes


def summarize(services: Services, notes: list[Note], mode: Mode, locale: str) -> list[Note]:
    """Summarize each batch, then combine the results until they fit in one batch."""
    for _ in range(MAX_ROUNDS):
        groups = list(batches(notes))
        notes = []
        for group in groups:
            passages = [Passage(note.text, note.heading) for note in group]
            notes += generate(
                partial(services.ai.summarize, passages, mode=mode, locale=locale),
                partial(supported, group),
            )
        if len(groups) == 1:
            break
    return notes


def create_summary(
    services: Services, user_id: UUID, document_id: UUID, mode: Mode, key: str | None = None
) -> Summary:
    with services.database.session() as session:
        document = owned_document(session, user_id, document_id)
        locale = require_consent(session, user_id).locale
        if document.status != "ready":
            raise AppError(409, "document_not_ready", "The document is not ready")
        chunks = session.scalars(
            select(Chunk).where(Chunk.document_id == document_id).order_by(Chunk.ordinal)
        ).all()
        passages = [Note(chunk.section, chunk.text, (chunk.id,)) for chunk in chunks]

    groups = len(list(batches(passages)))
    run = begin_or_replay(
        services,
        user_id,
        "summary",
        # Several batches need at least one more call to combine them.
        units=groups if groups == 1 else groups + 1,
        key=key,
        target=document_id,
    )
    if isinstance(run, Replay):
        with services.database.session() as session:
            stored = session.get(Summary, run.resource_id)
        if stored is None:
            raise not_found()
        return stored

    with run:
        points = summarize(run.services, passages, mode, locale)

        with services.database.session() as session:
            owned_document(session, user_id, document_id)
            chunk_ids = {chunk_id for point in points for chunk_id in point.chunk_ids}
            lock_sources(session, chunk_ids)
            # One saved summary per mode: a new one replaces the last.
            session.execute(
                delete(Summary).where(Summary.document_id == document_id, Summary.mode == mode)
            )
            summary = Summary(document_id=document_id, mode=mode, content=to_content(points))
            session.add(summary)
            session.flush()
            session.refresh(summary)
            session.add_all(
                SummarySource(summary_id=summary.id, chunk_id=chunk_id) for chunk_id in chunk_ids
            )
            run.complete(session, summary.id)
    return summary


def to_content(points: list[Note]) -> list[dict]:
    sections: list[dict] = []
    for point in points:
        if not sections or sections[-1]["heading"] != point.heading:
            sections.append({"heading": point.heading, "points": []})
        sections[-1]["points"].append(
            {"text": point.text, "chunk_ids": [str(chunk_id) for chunk_id in point.chunk_ids]}
        )
    return sections


def saved_summaries(session: Session, document: Document) -> list[Summary]:
    return list(
        session.scalars(
            select(Summary)
            .where(Summary.document_id == document.id)
            .order_by(Summary.created_at.desc(), Summary.id)
        )
    )

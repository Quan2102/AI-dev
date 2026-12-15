"""Process one uploaded document: parse, chunk, embed, then store everything at once."""

from sqlalchemy import delete

from app.core.container import Services
from app.models import Chunk, Document
from app.modules.ingestion.chunking import ChunkDraft, chunk
from app.modules.ingestion.parsing import parse
from app.modules.jobs.service import ClaimedJob, complete, heartbeat

EMBEDDING_BATCH = 50


def embedding_text(draft: ChunkDraft) -> str:
    """The section title often holds the words that a question uses."""
    return f"{draft.section}\n{draft.text}" if draft.section else draft.text


def ingest(services: Services, claimed: ClaimedJob) -> None:
    with services.database.session() as session:
        document = session.get_one(Document, claimed.document_id)
    data = services.storage.get(document.object_key)
    parsed = parse(data, document.mime)
    drafts = chunk(parsed.segments)

    vectors: list[list[float]] = []
    for first in range(0, len(drafts), EMBEDDING_BATCH):
        # Renewing the lease also stops early when the document has been deleted.
        heartbeat(services.database, claimed)
        batch = drafts[first : first + EMBEDDING_BATCH]
        vectors += services.ai.embed([embedding_text(draft) for draft in batch])

    with services.database.session() as session:
        # Fencing first: a worker that lost its lease must not replace newer chunks.
        complete(session, claimed)
        session.execute(delete(Chunk).where(Chunk.document_id == document.id))
        session.add_all(
            Chunk(
                document_id=document.id,
                ordinal=draft.ordinal,
                text=draft.text,
                char_start=draft.char_start,
                char_end=draft.char_end,
                page_start=draft.page,
                page_end=draft.page,
                section=draft.section,
                embedding=vector,
                embedding_model=services.ai.embedding_model,
            )
            for draft, vector in zip(drafts, vectors, strict=True)
        )
        session.get_one(Document, document.id).page_count = parsed.page_count

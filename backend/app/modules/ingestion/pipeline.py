"""Process one uploaded document: parse, chunk, embed, find topics, then store it all at once."""

from sqlalchemy import delete

from app.adapters.ai.base import Passage
from app.core.container import Services
from app.models import Chunk, Document, Workspace
from app.modules.auth.service import require_consent
from app.modules.generation import generate
from app.modules.ingestion.chunking import ChunkDraft, chunk
from app.modules.ingestion.parsing import parse
from app.modules.ingestion.topics import save_topics, validate_topics
from app.modules.jobs.service import ClaimedJob, complete, heartbeat
from app.modules.usage.service import begin

EMBEDDING_BATCH = 50


def embedding_text(draft: ChunkDraft) -> str:
    """The section title often holds the words that a question uses."""
    return f"{draft.section}\n{draft.text}" if draft.section else draft.text


def ingest(services: Services, claimed: ClaimedJob) -> None:
    with services.database.session() as session:
        document = session.get_one(Document, claimed.document_id)
        owner_id = session.get_one(Workspace, document.workspace_id).owner_id
        # Consent may have been withdrawn after the upload.
        locale = require_consent(session, owner_id).locale
    data = services.storage.get(document.object_key)
    parsed = parse(data, document.mime)
    drafts = chunk(parsed.segments)

    # Reserving first means that no embedding is paid for when the daily quota is used up.
    with begin(services, owner_id, "ingestion") as run:
        vectors: list[list[float]] = []
        for first in range(0, len(drafts), EMBEDDING_BATCH):
            # Renewing the lease also stops early when the document has been deleted.
            heartbeat(services.database, claimed)
            batch = drafts[first : first + EMBEDDING_BATCH]
            vectors += run.services.ai.embed([embedding_text(draft) for draft in batch])

        heartbeat(services.database, claimed)
        passages = [Passage(draft.text, draft.section) for draft in drafts]
        topics = generate(
            lambda: run.services.ai.topics(passages, locale=locale),
            lambda found: validate_topics(found, len(passages)),
        )

    with services.database.session() as session:
        # Fencing first: a worker that lost its lease must not replace newer chunks.
        complete(session, claimed)
        session.execute(delete(Chunk).where(Chunk.document_id == document.id))
        chunks = [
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
        ]
        session.add_all(chunks)
        session.flush()
        save_topics(session, document.workspace_id, topics, [chunk.id for chunk in chunks])
        session.get_one(Document, document.id).page_count = parsed.page_count

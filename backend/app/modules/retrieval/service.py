"""Vector search limited to one workspace. The caller has already checked its owner."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select

from app.adapters.ai.base import Passage
from app.core.container import Services
from app.core.errors import AppError
from app.models import Chunk, Document

TOP_K = 6


@dataclass(frozen=True)
class Hit:
    chunk_id: UUID
    filename: str
    text: str
    section: str | None

    def passage(self) -> Passage:
        return Passage(self.text, self.section)


def require_ready_documents(services: Services, workspace_id: UUID) -> None:
    with services.database.session() as session:
        ready = session.scalar(
            select(Document.id)
            .where(Document.workspace_id == workspace_id, Document.status == "ready")
            .limit(1)
        )
    if ready is None:
        raise AppError(409, "no_ready_documents", "No document in this workspace is ready")


def search(services: Services, workspace_id: UUID, question: str) -> list[Hit]:
    """Exact cosine search, so no relevant passage is missed at pilot size."""
    vector = services.ai.embed([question], query=True)[0]
    distance = Chunk.embedding.cosine_distance(vector)
    query = (
        select(Chunk.id, Document.filename, Chunk.text, Chunk.section)
        .join(Document, Document.id == Chunk.document_id)
        .where(
            Document.workspace_id == workspace_id,
            Document.status == "ready",
            # Vectors from different models are not comparable.
            Chunk.embedding_model == services.ai.embedding_model,
            distance <= 1 - services.ai.min_similarity,
        )
        .order_by(distance, Chunk.id)
        .limit(TOP_K)
    )
    with services.database.session() as session:
        return [Hit(*row) for row in session.execute(query)]

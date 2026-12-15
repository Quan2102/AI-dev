from datetime import datetime
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Chunk, Document, Summary
from app.modules.chat.grounding import excerpt, with_markers
from app.modules.retrieval.citations import CitationOut, citation
from app.modules.summaries.service import Mode


class SectionOut(BaseModel):
    heading: str | None
    points: list[str]


class SummaryOut(BaseModel):
    id: UUID
    document_id: UUID
    mode: Mode
    created_at: datetime
    sections: list[SectionOut]
    citations: list[CitationOut]


def summary_out(session: Session, summary: Summary) -> SummaryOut:
    """Number the passages in reading order and quote the part behind the first point."""
    numbers: dict[str, int] = {}
    claims: dict[str, str] = {}
    sections = []
    for section in summary.content:
        points = []
        for point in section["points"]:
            for chunk_id in point["chunk_ids"]:
                numbers.setdefault(chunk_id, len(numbers) + 1)
                claims.setdefault(chunk_id, point["text"])
            points.append(with_markers(point["text"], [numbers[i] for i in point["chunk_ids"]]))
        sections.append(SectionOut(heading=section["heading"], points=points))
    document = session.get_one(Document, summary.document_id)
    chunks = session.scalars(select(Chunk).where(Chunk.id.in_([UUID(key) for key in numbers])))
    citations = [
        citation(
            numbers[str(chunk.id)], chunk, document, excerpt(chunk.text, claims[str(chunk.id)])
        )
        for chunk in chunks
    ]
    return SummaryOut(
        id=summary.id,
        document_id=summary.document_id,
        mode=summary.mode,
        created_at=summary.created_at,
        sections=sections,
        citations=sorted(citations, key=lambda item: item.number),
    )

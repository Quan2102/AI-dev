"""Wire format for a source location, shared by chat, summaries and quizzes."""

from uuid import UUID

from pydantic import BaseModel

from app.models import Chunk, Document


class CitationOut(BaseModel):
    number: int
    chunk_id: UUID
    document_id: UUID
    filename: str
    page_start: int | None
    page_end: int | None
    section: str | None
    quote: str


def citation(number: int, chunk: Chunk, document: Document, quote: str) -> CitationOut:
    return CitationOut(
        number=number,
        chunk_id=chunk.id,
        document_id=document.id,
        filename=document.filename,
        page_start=chunk.page_start,
        page_end=chunk.page_end,
        section=chunk.section,
        quote=quote,
    )

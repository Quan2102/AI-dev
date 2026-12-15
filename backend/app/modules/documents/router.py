from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, File, Query, UploadFile
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from app.core.deps import ServicesDep, SessionDep, UserDep
from app.core.pagination import Cursor, Limit, Page, paginate
from app.models import Document
from app.modules.documents import service
from app.modules.summaries.schemas import SummaryOut, summary_out
from app.modules.summaries.service import saved_summaries
from app.modules.workspaces.service import owned_workspace

router = APIRouter(tags=["documents"])

Include = Annotated[str, Query(pattern=r"^((content|summaries)(,(content|summaries))*)?$")]


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    filename: str
    mime: str
    size: int
    status: Literal["queued", "processing", "ready", "failed"]
    error_code: str | None
    page_count: int | None
    created_at: datetime


class PassageOut(BaseModel):
    chunk_id: UUID
    page: int | None
    section: str | None
    text: str


class DocumentDetailOut(DocumentOut):
    content: list[PassageOut] | None = None
    summaries: list[SummaryOut] | None = None


class QueuedOut(BaseModel):
    document: DocumentOut
    job_id: UUID


class SourceOut(BaseModel):
    url: str
    expires_at: datetime


@router.get("/workspaces/{workspace_id}/documents")
def list_documents(
    workspace_id: UUID,
    user: UserDep,
    session: SessionDep,
    cursor: Cursor = None,
    limit: Limit = 20,
) -> Page[DocumentOut]:
    owned_workspace(session, user.id, workspace_id)
    query = select(Document).where(
        Document.workspace_id == workspace_id, Document.status != "deleting"
    )
    rows, next_cursor = paginate(session, query, Document, cursor, limit)
    return Page(items=[DocumentOut.model_validate(row) for row in rows], next_cursor=next_cursor)


@router.post("/workspaces/{workspace_id}/documents", status_code=202)
def upload_document(
    workspace_id: UUID,
    file: Annotated[UploadFile, File()],
    user: UserDep,
    services: ServicesDep,
) -> QueuedOut:
    data = file.file.read(services.settings.max_upload_bytes + 1)
    document, job = service.upload_document(
        services, user.id, workspace_id, file.filename or "", data
    )
    return QueuedOut(document=DocumentOut.model_validate(document), job_id=job.id)


@router.get("/documents/{document_id}")
def read_document(
    document_id: UUID, user: UserDep, session: SessionDep, include: Include = ""
) -> DocumentDetailOut:
    document = service.owned_document(session, user.id, document_id)
    detail = DocumentDetailOut(**DocumentOut.model_validate(document).model_dump())
    parts = include.split(",")
    if "summaries" in parts:
        detail.summaries = [
            summary_out(session, summary) for summary in saved_summaries(session, document)
        ]
    if "content" in parts:
        detail.content = [
            PassageOut(chunk_id=chunk.id, page=chunk.page_start, section=chunk.section, text=text)
            for chunk, text in service.read_content(session, document)
        ]
    return detail


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: UUID, user: UserDep, services: ServicesDep) -> None:
    service.delete_document(services, user.id, document_id)


@router.get("/documents/{document_id}/source")
def read_source(document_id: UUID, user: UserDep, services: ServicesDep) -> SourceOut:
    with services.database.session() as session:
        document = service.owned_document(session, user.id, document_id)
    expires_in = service.SOURCE_LINK_SECONDS
    url = services.storage.signed_url(
        document.object_key, document.filename, document.mime, expires_in
    )
    return SourceOut(url=url, expires_at=datetime.now(UTC) + timedelta(seconds=expires_in))


@router.post("/documents/{document_id}/retry", status_code=202)
def retry_document(document_id: UUID, user: UserDep, session: SessionDep) -> QueuedOut:
    document, job = service.retry_document(session, user.id, document_id)
    return QueuedOut(document=DocumentOut.model_validate(document), job_id=job.id)

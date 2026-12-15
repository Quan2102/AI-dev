"""Document lifecycle: store, queue, link, retry and delete."""

import hashlib
import logging
from uuid import UUID, uuid4

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.core.container import Services
from app.core.errors import AppError, not_found
from app.models import (
    Chunk,
    Document,
    Job,
    Message,
    MessageSource,
    Question,
    QuestionSource,
    Quiz,
    Topic,
    TopicSource,
    Workspace,
)
from app.modules.auth.service import require_consent
from app.modules.documents.validation import clean_filename, detect_type
from app.modules.ingestion.topics import lock_topics
from app.modules.learning.mastery import recompute
from app.modules.workspaces.service import lock_owner, owned_workspace

logger = logging.getLogger("studyflow.documents")

MAX_DOCUMENTS = 5
SOURCE_LINK_SECONDS = 300


def owned_document(session: Session, user_id: UUID, document_id: UUID) -> Document:
    document = session.scalar(
        select(Document)
        .join(Workspace)
        .where(
            Document.id == document_id,
            Workspace.owner_id == user_id,
            Document.status != "deleting",
        )
    )
    if document is None:
        raise not_found()
    return document


def read_content(session: Session, document: Document) -> list[tuple[Chunk, str]]:
    """Passages in reading order, without the text that each one repeats from the previous."""
    passages = []
    position = 0
    for chunk in session.scalars(
        select(Chunk).where(Chunk.document_id == document.id).order_by(Chunk.ordinal)
    ):
        passages.append((chunk, chunk.text[max(0, position - chunk.char_start) :]))
        position = chunk.char_end
    return passages


def _check_capacity(session: Session, user_id: UUID, workspace_id: UUID, checksum: str) -> None:
    lock_owner(session, user_id)
    owned_workspace(session, user_id, workspace_id)
    active = (
        select(Document)
        .join(Workspace)
        .where(Workspace.owner_id == user_id, Document.status != "deleting")
    )
    if (session.scalar(select(func.count()).select_from(active.subquery())) or 0) >= MAX_DOCUMENTS:
        raise AppError(409, "limit_reached", f"At most {MAX_DOCUMENTS} documents")
    duplicate = active.where(Document.workspace_id == workspace_id, Document.checksum == checksum)
    if session.scalar(duplicate.limit(1)) is not None:
        raise AppError(409, "duplicate_document", "This file is already in the workspace")


def upload_document(
    services: Services, user_id: UUID, workspace_id: UUID, raw_name: str, data: bytes
) -> tuple[Document, Job]:
    with services.database.session() as session:
        owned_workspace(session, user_id, workspace_id)
        require_consent(session, user_id)
    if len(data) > services.settings.max_upload_bytes:
        raise AppError(413, "file_too_large", "The file is too large")
    filename = clean_filename(raw_name)
    mime = detect_type(filename, data)
    checksum = hashlib.sha256(data).hexdigest()
    with services.database.session() as session:
        _check_capacity(session, user_id, workspace_id, checksum)

    # Store first: a row never points to a file that does not exist.
    key = f"{user_id.hex}/{uuid4().hex}"
    services.storage.put(key, data, mime)
    try:
        with services.database.session() as session:
            # Another upload may have finished while this file was being stored.
            _check_capacity(session, user_id, workspace_id, checksum)
            document = Document(
                workspace_id=workspace_id,
                filename=filename,
                object_key=key,
                mime=mime,
                size=len(data),
                checksum=checksum,
                status="queued",
            )
            session.add(document)
            session.flush()
            session.refresh(document)
            job = queue_job(session, document, "ingest")
    except Exception:
        services.storage.delete(key)
        raise
    return document, job


def queue_job(session: Session, document: Document, kind: str) -> Job:
    """Replace any open job. A worker that still holds the old one loses its right to write."""
    session.execute(
        update(Job)
        .where(Job.document_id == document.id, Job.state.in_(("queued", "processing")))
        .values(state="failed", error_code="superseded", lease_until=None)
    )
    job = Job(document_id=document.id, kind=kind, state="queued", attempts=0)
    session.add(job)
    session.flush()
    return job


def retry_document(session: Session, user_id: UUID, document_id: UUID) -> tuple[Document, Job]:
    document = owned_document(session, user_id, document_id)
    session.refresh(document, with_for_update=True)
    if document.status != "failed":
        raise AppError(409, "not_failed", "Only a failed document can be retried")
    document.status = "queued"
    document.error_code = None
    return document, queue_job(session, document, "ingest")


def delete_document(services: Services, user_id: UUID, document_id: UUID) -> None:
    """Hide the document at once. If storage fails, the queued job finishes the cleanup."""
    with services.database.session() as session:
        lock_owner(session, user_id)
        document = owned_document(session, user_id, document_id)
        # A worker also locks the job before the document, so the two cannot deadlock.
        queue_job(session, document, "delete")
        document.status = "deleting"
        withdraw_derived(session, user_id, document)
    try:
        purge_document(services, document_id)
    except AppError as exc:
        logger.warning("document cleanup deferred: %s", exc.code)


def withdraw_derived(session: Session, user_id: UUID, document: Document) -> None:
    """Remove content that relies on the document but is not deleted with its row."""
    chunk_ids = select(Chunk.id).where(Chunk.document_id == document.id)
    lock_topics(session, document.workspace_id)
    # A quiz with a missing question could not be graded fairly, so the whole quiz goes.
    affected = (
        select(Question.quiz_id)
        .join(QuestionSource, QuestionSource.question_id == Question.id)
        .where(QuestionSource.chunk_id.in_(chunk_ids))
    )
    quiz_ids = list(session.scalars(affected.distinct()))
    topic_ids = list(
        session.scalars(select(Question.topic_id).where(Question.quiz_id.in_(quiz_ids)).distinct())
    )
    session.execute(
        delete(Quiz).where(Quiz.id.in_(quiz_ids)).execution_options(synchronize_session=False)
    )
    session.execute(
        delete(TopicSource)
        .where(TopicSource.chunk_id.in_(chunk_ids))
        .execution_options(synchronize_session=False)
    )
    with_source = select(TopicSource.topic_id)
    session.execute(
        delete(Topic)
        .where(Topic.workspace_id == document.workspace_id, Topic.id.not_in(with_source))
        .execution_options(synchronize_session=False)
    )
    recompute(session, user_id, topic_ids)
    citing = select(MessageSource.message_id).where(MessageSource.chunk_id.in_(chunk_ids))
    session.execute(
        update(Message)
        .where(Message.id.in_(citing))
        .values(text="", status="source_deleted")
        .execution_options(synchronize_session=False)
    )


def purge_document(services: Services, document_id: UUID) -> None:
    """Remove the file, then the row and everything derived from it. Safe to repeat."""
    with services.database.session() as session:
        key = session.scalar(select(Document.object_key).where(Document.id == document_id))
    if key is None:
        return
    services.storage.delete(key)
    with services.database.session() as session:
        document = session.get(Document, document_id, with_for_update=True)
        if document is not None:
            session.delete(document)


def purge_workspace(services: Services, workspace_id: UUID) -> None:
    """Delete every file before the workspace row, so no file is left without an owner."""
    while True:
        with services.database.session() as session:
            # The lock makes new uploads wait. After the deletion they fail and remove their file.
            workspace = session.get(Workspace, workspace_id, with_for_update=True)
            if workspace is None:
                return
            document_ids = session.scalars(
                select(Document.id).where(Document.workspace_id == workspace_id)
            ).all()
            if not document_ids:
                session.delete(workspace)
                return
        for document_id in document_ids:
            purge_document(services, document_id)

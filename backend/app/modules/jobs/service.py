"""Durable job queue in PostgreSQL.

`attempts` doubles as a fencing token. Each claim increments it, so a worker whose lease
was taken over fails `hold` and cannot write.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.orm import Session

from app.core.db import Database
from app.core.errors import not_found
from app.models import Document, Job, Workspace

MAX_ATTEMPTS = 3
MAX_CONCURRENT = 2
LEASE = timedelta(seconds=120)
MAX_BACKOFF_SECONDS = 3600
_CLAIM_LOCK = 7305102


class LeaseLost(Exception):
    """Another worker owns the job, or the document was deleted or retried meanwhile."""


@dataclass(frozen=True)
class ClaimedJob:
    id: UUID
    document_id: UUID
    kind: str
    attempt: int


def owned_job(session: Session, user_id: UUID, job_id: UUID) -> Job:
    job = session.scalar(
        select(Job)
        .join(Document)
        .join(Workspace)
        .where(Job.id == job_id, Workspace.owner_id == user_id, Document.status != "deleting")
    )
    if job is None:
        raise not_found()
    return job


def claim(database: Database) -> ClaimedJob | None:
    """Take the oldest due job, including one whose previous worker stopped responding."""
    with database.session() as session:
        # Counting running jobs and claiming one must be a single step across processes.
        session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": _CLAIM_LOCK})
        now = datetime.now(UTC)
        running = session.scalar(
            select(func.count())
            .select_from(Job)
            .where(Job.state == "processing", Job.lease_until > now)
        )
        if (running or 0) >= MAX_CONCURRENT:
            return None
        due = or_(
            and_(Job.state == "queued", or_(Job.lease_until.is_(None), Job.lease_until <= now)),
            and_(Job.state == "processing", Job.lease_until <= now),
        )
        while True:
            job = session.scalar(
                select(Job)
                .where(due)
                .order_by(Job.created_at, Job.id)
                .limit(1)
                .with_for_update(skip_locked=True)
            )
            if job is None:
                return None
            if job.state == "processing" and job.attempts >= MAX_ATTEMPTS and job.kind == "ingest":
                # The process died three times on this job. Stop before it happens again.
                _fail(session, job, "processing_failed")
                session.flush()
                continue
            job.state = "processing"
            job.attempts += 1
            job.lease_until = now + LEASE
            if job.kind == "ingest":
                document = session.get_one(Document, job.document_id)
                document.status, document.error_code = "processing", None
            return ClaimedJob(job.id, job.document_id, job.kind, job.attempts)


def hold(session: Session, claimed: ClaimedJob) -> Job:
    """Lock the job and extend its lease, or raise LeaseLost. Call before every write."""
    job = session.scalar(
        select(Job)
        .where(Job.id == claimed.id, Job.state == "processing", Job.attempts == claimed.attempt)
        .with_for_update()
    )
    if job is None:
        raise LeaseLost
    job.lease_until = datetime.now(UTC) + LEASE
    return job


def heartbeat(database: Database, claimed: ClaimedJob) -> None:
    with database.session() as session:
        hold(session, claimed)


def complete(session: Session, claimed: ClaimedJob) -> None:
    """Finish inside the caller's transaction, so results and state commit together."""
    job = hold(session, claimed)
    job.state, job.lease_until, job.error_code = "done", None, None
    document = session.get_one(Document, claimed.document_id)
    document.status, document.error_code = "ready", None


def fail(
    database: Database,
    claimed: ClaimedJob,
    code: str,
    *,
    permanent: bool,
    retry_after: int | None = None,
) -> None:
    with database.session() as session:
        job = hold(session, claimed)
        out_of_attempts = claimed.attempt >= MAX_ATTEMPTS and claimed.kind == "ingest"
        if permanent or out_of_attempts:
            _fail(session, job, code)
            return
        delay = min(5 * 2 ** min(claimed.attempt, 10), MAX_BACKOFF_SECONDS)
        job.state = "queued"
        job.error_code = code
        job.lease_until = datetime.now(UTC) + timedelta(seconds=max(delay, retry_after or 0))
        if claimed.kind == "ingest":
            document = session.get_one(Document, claimed.document_id)
            document.status = "queued"
            # Explain a long wait, such as an exhausted daily quota. Short ones pass unnoticed.
            long_wait = retry_after is not None and retry_after > MAX_BACKOFF_SECONDS
            document.error_code = code if long_wait else None


def _fail(session: Session, job: Job, code: str) -> None:
    job.state, job.error_code, job.lease_until = "failed", code, None
    if job.kind == "ingest":
        document = session.get_one(Document, job.document_id)
        document.status, document.error_code = "failed", code

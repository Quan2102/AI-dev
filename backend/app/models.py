"""Database mapping. docs/DATABASE.md explains the constraints."""

import uuid
from datetime import date, datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


def new_id() -> Mapped[uuid.UUID]:
    return mapped_column(Uuid, primary_key=True, default=uuid.uuid4)


def parent(target: str, *, primary_key: bool = False, index: bool = True) -> Any:
    """A foreign key whose row disappears with its parent."""
    return mapped_column(
        Uuid,
        ForeignKey(target, ondelete="CASCADE"),
        primary_key=primary_key,
        index=index and not primary_key,
        nullable=False,
    )


def created() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


def one_of(column: str, *values: str) -> CheckConstraint:
    allowed = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=column)


class Profile(Base):
    __tablename__ = "profiles"
    __table_args__ = (
        one_of("locale", "vi", "en"),
        one_of("theme", "system", "light", "dark"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    locale: Mapped[str] = mapped_column(Text, default="vi", server_default="vi")
    theme: Mapped[str] = mapped_column(Text, default="system", server_default="system")
    consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created()


class Workspace(Base):
    __tablename__ = "workspaces"

    id: Mapped[uuid.UUID] = new_id()
    owner_id: Mapped[uuid.UUID] = parent("profiles.user_id")
    title: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = created()


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (one_of("status", "queued", "processing", "ready", "failed", "deleting"),)

    id: Mapped[uuid.UUID] = new_id()
    workspace_id: Mapped[uuid.UUID] = parent("workspaces.id")
    filename: Mapped[str] = mapped_column(Text)
    object_key: Mapped[str] = mapped_column(Text, unique=True)
    mime: Mapped[str] = mapped_column(Text)
    size: Mapped[int] = mapped_column(BigInteger)
    checksum: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, default="queued")
    error_code: Mapped[str | None] = mapped_column(Text)
    page_count: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = created()


class Chunk(Base):
    __tablename__ = "chunks"
    __table_args__ = (UniqueConstraint("document_id", "ordinal", "embedding_model"),)

    id: Mapped[uuid.UUID] = new_id()
    document_id: Mapped[uuid.UUID] = parent("documents.id", index=False)
    ordinal: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    char_start: Mapped[int] = mapped_column(Integer)
    char_end: Mapped[int] = mapped_column(Integer)
    page_start: Mapped[int | None] = mapped_column(Integer)
    page_end: Mapped[int | None] = mapped_column(Integer)
    section: Mapped[str | None] = mapped_column(Text)
    embedding: Mapped[Any] = mapped_column(Vector(768), nullable=False)
    embedding_model: Mapped[str] = mapped_column(Text)


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        one_of("kind", "ingest", "delete"),
        one_of("state", "queued", "processing", "done", "failed"),
        Index("ix_jobs_state_lease_until", "state", "lease_until"),
    )

    id: Mapped[uuid.UUID] = new_id()
    document_id: Mapped[uuid.UUID] = parent("documents.id")
    kind: Mapped[str] = mapped_column(Text, default="ingest")
    state: Mapped[str] = mapped_column(Text, default="queued")
    # Queued: earliest time to run. Processing: when the lease expires.
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error_code: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created()


class Topic(Base):
    __tablename__ = "topics"
    __table_args__ = (UniqueConstraint("workspace_id", "normalized_label"),)

    id: Mapped[uuid.UUID] = new_id()
    workspace_id: Mapped[uuid.UUID] = parent("workspaces.id", index=False)
    label: Mapped[str] = mapped_column(Text)
    normalized_label: Mapped[str] = mapped_column(Text)


class TopicSource(Base):
    __tablename__ = "topic_sources"

    topic_id: Mapped[uuid.UUID] = parent("topics.id", primary_key=True)
    chunk_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chunks.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = new_id()
    workspace_id: Mapped[uuid.UUID] = parent("workspaces.id")
    title: Mapped[str] = mapped_column(Text, default="", server_default="")
    created_at: Mapped[datetime] = created()


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        one_of("role", "user", "assistant"),
        one_of("status", "answered", "abstained", "source_deleted"),
        Index("ix_messages_conversation_id_created_at", "conversation_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = new_id()
    conversation_id: Mapped[uuid.UUID] = parent("conversations.id", index=False)
    role: Mapped[str] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, default="answered")
    created_at: Mapped[datetime] = created()


class MessageSource(Base):
    __tablename__ = "message_sources"

    message_id: Mapped[uuid.UUID] = parent("messages.id", primary_key=True)
    chunk_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chunks.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    ordinal: Mapped[int] = mapped_column(Integer)


class Summary(Base):
    __tablename__ = "summaries"
    __table_args__ = (one_of("mode", "quick", "detailed", "key_concepts", "exam_review"),)

    id: Mapped[uuid.UUID] = new_id()
    document_id: Mapped[uuid.UUID] = parent("documents.id")
    mode: Mapped[str] = mapped_column(Text)
    content: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = created()


class SummarySource(Base):
    __tablename__ = "summary_sources"

    summary_id: Mapped[uuid.UUID] = parent("summaries.id", primary_key=True)
    chunk_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chunks.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class Quiz(Base):
    __tablename__ = "quizzes"
    __table_args__ = (one_of("difficulty", "easy", "medium", "hard"),)

    id: Mapped[uuid.UUID] = new_id()
    workspace_id: Mapped[uuid.UUID] = parent("workspaces.id")
    title: Mapped[str] = mapped_column(Text)
    difficulty: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = created()


class Question(Base):
    __tablename__ = "questions"
    __table_args__ = (
        one_of("type", "mcq", "true_false"),
        UniqueConstraint("quiz_id", "ordinal"),
    )

    id: Mapped[uuid.UUID] = new_id()
    quiz_id: Mapped[uuid.UUID] = parent("quizzes.id", index=False)
    topic_id: Mapped[uuid.UUID] = parent("topics.id")
    ordinal: Mapped[int] = mapped_column(Integer)
    type: Mapped[str] = mapped_column(Text)
    prompt: Mapped[str] = mapped_column(Text)
    options_json: Mapped[list[dict[str, str]]] = mapped_column(JSONB)
    correct_answer: Mapped[str] = mapped_column(Text)
    explanation: Mapped[str] = mapped_column(Text)
    # Hash of the normalized prompt: repeated questions count once as evidence.
    fingerprint: Mapped[str] = mapped_column(Text)


class QuestionSource(Base):
    __tablename__ = "question_sources"

    question_id: Mapped[uuid.UUID] = parent("questions.id", primary_key=True)
    chunk_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chunks.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class Attempt(Base):
    __tablename__ = "attempts"
    __table_args__ = (
        one_of("state", "in_progress", "submitted"),
        Index(
            "uq_attempts_open",
            "quiz_id",
            "user_id",
            unique=True,
            postgresql_where=text("state = 'in_progress'"),
        ),
    )

    id: Mapped[uuid.UUID] = new_id()
    quiz_id: Mapped[uuid.UUID] = parent("quizzes.id")
    user_id: Mapped[uuid.UUID] = parent("profiles.user_id")
    state: Mapped[str] = mapped_column(Text, default="in_progress")
    started_at: Mapped[datetime] = created()
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    score: Mapped[float | None] = mapped_column(Float)


class Answer(Base):
    __tablename__ = "answers"

    attempt_id: Mapped[uuid.UUID] = parent("attempts.id", primary_key=True)
    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    response: Mapped[str | None] = mapped_column(Text)
    correct: Mapped[bool | None] = mapped_column(Boolean)


class Mastery(Base):
    __tablename__ = "mastery"
    __table_args__ = (CheckConstraint("score BETWEEN 0 AND 100", name="score"),)

    user_id: Mapped[uuid.UUID] = parent("profiles.user_id", primary_key=True)
    topic_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    score: Mapped[float] = mapped_column(Float)
    evidence_count: Mapped[int] = mapped_column(Integer)
    assessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class MasteryEvent(Base):
    __tablename__ = "mastery_events"

    attempt_id: Mapped[uuid.UUID] = parent("attempts.id", primary_key=True)
    topic_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    score_before: Mapped[float | None] = mapped_column(Float)
    score_after: Mapped[float] = mapped_column(Float)


class UsageEvent(Base):
    __tablename__ = "usage_events"
    __table_args__ = (
        one_of("status", "reserved", "consumed", "released"),
        UniqueConstraint("user_id", "operation", "idempotency_key"),
        Index("ix_usage_events_status_created_at", "status", "created_at"),
    )

    id: Mapped[uuid.UUID] = new_id()
    user_id: Mapped[uuid.UUID] = parent("profiles.user_id", index=False)
    operation: Mapped[str] = mapped_column(Text)
    units: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(Text)
    idempotency_key: Mapped[str | None] = mapped_column(Text)
    resource_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_at: Mapped[datetime] = created()


class DailyUsage(Base):
    __tablename__ = "daily_usage"
    __table_args__ = (
        CheckConstraint("reserved >= 0", name="reserved"),
        CheckConstraint("consumed >= 0", name="consumed"),
    )

    # "global" or "user:<uuid>"
    scope: Mapped[str] = mapped_column(Text, primary_key=True)
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    operation: Mapped[str] = mapped_column(Text, primary_key=True)
    reserved: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    consumed: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

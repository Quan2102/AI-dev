"""Conversations and grounded answers."""

from datetime import UTC, datetime
from uuid import UUID, uuid4, uuid5

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.ai.base import Turn
from app.core.container import Services
from app.core.errors import not_found
from app.models import Conversation, Message, MessageSource, Workspace
from app.modules.auth.service import require_consent
from app.modules.chat.grounding import ground
from app.modules.generation import generate
from app.modules.retrieval.service import require_ready_documents, search
from app.modules.retrieval.sources import lock_sources
from app.modules.usage.service import Replay, begin_or_replay

HISTORY_MESSAGES = 6


def owned_conversation(session: Session, user_id: UUID, conversation_id: UUID) -> Conversation:
    conversation = session.scalar(
        select(Conversation)
        .join(Workspace)
        .where(Conversation.id == conversation_id, Workspace.owner_id == user_id)
    )
    if conversation is None:
        raise not_found()
    return conversation


def recent_turns(session: Session, conversation_id: UUID) -> list[Turn]:
    rows = session.scalars(
        select(Message)
        .where(Message.conversation_id == conversation_id, Message.status == "answered")
        .order_by(Message.created_at.desc())
        .limit(HISTORY_MESSAGES)
    ).all()
    return [Turn(row.role, row.text) for row in reversed(rows)]


def answer_id(question_id: UUID) -> UUID:
    """Derived from the question, so a repeated request finds both messages."""
    return uuid5(question_id, "answer")


def _stored_exchange(services: Services, question_id: UUID) -> tuple[Message, Message]:
    with services.database.session() as session:
        asked = session.get(Message, question_id)
        answer = session.get(Message, answer_id(question_id))
    if asked is None or answer is None:
        raise not_found()
    return asked, answer


def ask(
    services: Services, user_id: UUID, conversation_id: UUID, question: str, key: str | None = None
) -> tuple[Message, Message]:
    """Answer from the workspace or abstain. A provider failure stores nothing."""
    asked_at = datetime.now(UTC)
    with services.database.session() as session:
        conversation = owned_conversation(session, user_id, conversation_id)
        locale = require_consent(session, user_id).locale
        history = recent_turns(session, conversation_id)
    require_ready_documents(services, conversation.workspace_id)

    run = begin_or_replay(services, user_id, "chat", key=key, target=conversation_id)
    if isinstance(run, Replay):
        return _stored_exchange(services, run.resource_id)

    asked_id = uuid4()
    with run:
        hits = search(run.services, conversation.workspace_id, question)
        grounded = None
        if hits:
            passages = [hit.passage() for hit in hits]
            grounded = generate(
                lambda: run.services.ai.answer(question, passages, history=history, locale=locale),
                lambda draft: ground(draft, len(passages)),
            )

        with services.database.session() as session:
            conversation = owned_conversation(session, user_id, conversation_id)
            if grounded:
                lock_sources(
                    session, [hits[position - 1].chunk_id for position in grounded.passages]
                )
            if not conversation.title:
                conversation.title = question[:80]
            asked = Message(
                id=asked_id,
                conversation_id=conversation_id,
                role="user",
                text=question,
                status="answered",
                created_at=asked_at,
            )
            answer = Message(
                id=answer_id(asked_id),
                conversation_id=conversation_id,
                role="assistant",
                text=grounded.text if grounded else "",
                status="answered" if grounded else "abstained",
                created_at=datetime.now(UTC),
            )
            session.add_all([asked, answer])
            session.flush()
            if grounded:
                session.add_all(
                    MessageSource(
                        message_id=answer.id, chunk_id=hits[position - 1].chunk_id, ordinal=number
                    )
                    for number, position in enumerate(grounded.passages, start=1)
                )
            run.complete(session, asked_id)
    return asked, answer

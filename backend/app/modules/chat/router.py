from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import IdempotencyKey, ServicesDep, SessionDep, UserDep
from app.core.pagination import Cursor, Limit, Page, paginate
from app.core.schemas import StrictModel
from app.models import Chunk, Conversation, Document, Message, MessageSource
from app.modules.chat import service
from app.modules.chat.grounding import claim_before, excerpt
from app.modules.retrieval.citations import CitationOut, citation
from app.modules.workspaces.service import owned_workspace

router = APIRouter(tags=["chat"])


class ConversationBody(StrictModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] = ""


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    title: str
    created_at: datetime


class QuestionBody(StrictModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class MessageOut(BaseModel):
    id: UUID
    role: Literal["user", "assistant"]
    text: str
    status: Literal["answered", "abstained", "source_deleted"]
    created_at: datetime
    citations: list[CitationOut]


class ExchangeOut(BaseModel):
    question: MessageOut
    answer: MessageOut


def messages_out(session: Session, messages: Sequence[Message]) -> list[MessageOut]:
    text = {message.id: message.text for message in messages}
    sources: dict[UUID, list[CitationOut]] = defaultdict(list)
    rows = session.execute(
        select(MessageSource, Chunk, Document)
        .join(Chunk, Chunk.id == MessageSource.chunk_id)
        .join(Document, Document.id == Chunk.document_id)
        .where(MessageSource.message_id.in_(text), Document.status != "deleting")
        .order_by(MessageSource.ordinal)
    )
    for source, chunk, document in rows:
        quote = excerpt(chunk.text, claim_before(text[source.message_id], source.ordinal))
        sources[source.message_id].append(citation(source.ordinal, chunk, document, quote))
    return [
        MessageOut(
            id=message.id,
            role=message.role,
            text=message.text,
            status=message.status,
            created_at=message.created_at,
            citations=sources[message.id],
        )
        for message in messages
    ]


@router.get("/workspaces/{workspace_id}/conversations")
def list_conversations(
    workspace_id: UUID, user: UserDep, session: SessionDep, cursor: Cursor = None, limit: Limit = 20
) -> Page[ConversationOut]:
    owned_workspace(session, user.id, workspace_id)
    query = select(Conversation).where(Conversation.workspace_id == workspace_id)
    rows, next_cursor = paginate(session, query, Conversation, cursor, limit)
    items = [ConversationOut.model_validate(row) for row in rows]
    return Page(items=items, next_cursor=next_cursor)


@router.post("/workspaces/{workspace_id}/conversations", status_code=201)
def create_conversation(
    workspace_id: UUID, body: ConversationBody, user: UserDep, session: SessionDep
) -> ConversationOut:
    owned_workspace(session, user.id, workspace_id)
    conversation = Conversation(workspace_id=workspace_id, title=body.title)
    session.add(conversation)
    session.flush()
    session.refresh(conversation)
    return ConversationOut.model_validate(conversation)


@router.get("/conversations/{conversation_id}/messages")
def list_messages(
    conversation_id: UUID,
    user: UserDep,
    session: SessionDep,
    cursor: Cursor = None,
    limit: Limit = 20,
) -> Page[MessageOut]:
    service.owned_conversation(session, user.id, conversation_id)
    query = select(Message).where(Message.conversation_id == conversation_id)
    rows, next_cursor = paginate(session, query, Message, cursor, limit)
    return Page(items=messages_out(session, rows), next_cursor=next_cursor)


@router.post("/conversations/{conversation_id}/messages", status_code=201)
def ask(
    conversation_id: UUID,
    body: QuestionBody,
    user: UserDep,
    services: ServicesDep,
    idempotency_key: IdempotencyKey = None,
) -> ExchangeOut:
    exchange = service.ask(services, user.id, conversation_id, body.text, idempotency_key)
    with services.database.session() as session:
        question, answer = messages_out(session, exchange)
    return ExchangeOut(question=question, answer=answer)

"""Export and delete everything that belongs to one learner."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.container import Services
from app.core.deps import CurrentUser
from app.models import (
    Attempt,
    Conversation,
    DailyUsage,
    Document,
    Message,
    Profile,
    Quiz,
    Workspace,
)
from app.modules.chat.router import messages_out
from app.modules.documents.router import DocumentOut
from app.modules.documents.service import purge_workspace, read_content
from app.modules.learning.router import workspace_mastery
from app.modules.quiz.router import attempt_out, quizzes_out
from app.modules.summaries.schemas import summary_out
from app.modules.summaries.service import saved_summaries
from app.modules.workspaces.service import lock_owner


def export_data(session: Session, user: CurrentUser) -> dict[str, Any]:
    """Reuse the public response models, so nothing is exported that the API would hide."""
    profile = session.get_one(Profile, user.id)
    workspaces = session.scalars(
        select(Workspace).where(Workspace.owner_id == user.id).order_by(Workspace.created_at)
    )
    return {
        "format": "studyflow-export-1",
        "exported_at": datetime.now(UTC).isoformat(),
        "account": {
            "email": user.email,
            "locale": profile.locale,
            "theme": profile.theme,
            "consent_at": profile.consent_at.isoformat() if profile.consent_at else None,
            "created_at": profile.created_at.isoformat(),
        },
        "workspaces": [_workspace(session, user.id, workspace) for workspace in workspaces],
    }


def _workspace(session: Session, user_id: UUID, workspace: Workspace) -> dict[str, Any]:
    documents = session.scalars(
        select(Document)
        .where(Document.workspace_id == workspace.id, Document.status != "deleting")
        .order_by(Document.created_at)
    ).all()
    conversations = session.scalars(
        select(Conversation)
        .where(Conversation.workspace_id == workspace.id)
        .order_by(Conversation.created_at)
    ).all()
    quizzes = session.scalars(
        select(Quiz).where(Quiz.workspace_id == workspace.id).order_by(Quiz.created_at)
    ).all()
    return {
        "title": workspace.title,
        "created_at": workspace.created_at.isoformat(),
        "documents": [_document(session, document) for document in documents],
        "conversations": [
            {
                "title": conversation.title,
                "created_at": conversation.created_at.isoformat(),
                "messages": [
                    message.model_dump(mode="json")
                    for message in messages_out(
                        session,
                        session.scalars(
                            select(Message)
                            .where(Message.conversation_id == conversation.id)
                            .order_by(Message.created_at)
                        ).all(),
                    )
                ],
            }
            for conversation in conversations
        ],
        "quizzes": [
            quiz.model_dump(mode="json") | {"attempts": _attempts(session, quiz.id)}
            for quiz in quizzes_out(session, quizzes)
        ],
        "mastery": [
            item.model_dump(mode="json")
            for item in workspace_mastery(session, user_id, workspace.id)
        ],
    }


def _document(session: Session, document: Document) -> dict[str, Any]:
    return DocumentOut.model_validate(document).model_dump(mode="json") | {
        "content": [
            {"page": chunk.page_start, "section": chunk.section, "text": text}
            for chunk, text in read_content(session, document)
        ],
        "summaries": [
            summary_out(session, summary).model_dump(mode="json")
            for summary in saved_summaries(session, document)
        ],
    }


def _attempts(session: Session, quiz_id: UUID) -> list[dict[str, Any]]:
    """Questions without an attempt are not listed, so their answers stay unknown."""
    attempts = session.scalars(
        select(Attempt).where(Attempt.quiz_id == quiz_id).order_by(Attempt.started_at)
    ).all()
    return [attempt_out(session, attempt).model_dump(mode="json") for attempt in attempts]


def delete_account(services: Services, user_id: UUID) -> None:
    """Files first, then rows, then the sign-in account. Each step can be repeated safely."""
    while True:
        with services.database.session() as session:
            # The lock makes a new workspace wait, so none can appear after the last check.
            lock_owner(session, user_id)
            workspace_ids = session.scalars(
                select(Workspace.id).where(Workspace.owner_id == user_id)
            ).all()
            if not workspace_ids:
                session.execute(delete(DailyUsage).where(DailyUsage.scope == f"user:{user_id}"))
                session.execute(delete(Profile).where(Profile.user_id == user_id))
                break
        for workspace_id in workspace_ids:
            purge_workspace(services, workspace_id)
    services.identity.delete_user(user_id)

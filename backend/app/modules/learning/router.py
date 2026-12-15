from collections import defaultdict
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import SessionDep, UserDep
from app.models import Attempt, Chunk, Document, Mastery, MasteryEvent, Topic, TopicSource
from app.modules.learning.mastery import Band, band, is_low_confidence, shown
from app.modules.learning.recommendations import Kind, TopicState, rank
from app.modules.workspaces.service import owned_workspace

router = APIRouter(tags=["learning"])


class TopicOut(BaseModel):
    id: UUID
    label: str


class ReadingOut(BaseModel):
    chunk_id: UUID
    document_id: UUID
    filename: str
    page_start: int | None
    page_end: int | None
    section: str | None


class EventOut(BaseModel):
    attempt_id: UUID
    assessed_at: datetime
    score: float


class TopicMasteryOut(BaseModel):
    topic: TopicOut
    # Null means that the topic was never assessed.
    score: float | None
    band: Band | None
    evidence_count: int
    low_confidence: bool
    assessed_at: datetime | None
    sources: list[ReadingOut]
    # Oldest first.
    history: list[EventOut]


class MasteryListOut(BaseModel):
    items: list[TopicMasteryOut]


def workspace_mastery(session: Session, user_id: UUID, workspace_id: UUID) -> list[TopicMasteryOut]:
    topics = session.execute(
        select(Topic, Mastery)
        .outerjoin(Mastery, (Mastery.topic_id == Topic.id) & (Mastery.user_id == user_id))
        .where(Topic.workspace_id == workspace_id)
        .order_by(Topic.label, Topic.id)
    ).all()
    topic_ids = [topic.id for topic, _ in topics]

    sources: dict[UUID, list[ReadingOut]] = defaultdict(list)
    for topic_id, chunk, document in session.execute(
        select(TopicSource.topic_id, Chunk, Document)
        .join(Chunk, Chunk.id == TopicSource.chunk_id)
        .join(Document, Document.id == Chunk.document_id)
        .where(TopicSource.topic_id.in_(topic_ids), Document.status == "ready")
        .order_by(Document.created_at, Document.id, Chunk.ordinal)
    ):
        sources[topic_id].append(
            ReadingOut(
                chunk_id=chunk.id,
                document_id=document.id,
                filename=document.filename,
                page_start=chunk.page_start,
                page_end=chunk.page_end,
                section=chunk.section,
            )
        )

    history: dict[UUID, list[EventOut]] = defaultdict(list)
    for event, submitted_at in session.execute(
        select(MasteryEvent, Attempt.submitted_at)
        .join(Attempt, Attempt.id == MasteryEvent.attempt_id)
        .where(MasteryEvent.topic_id.in_(topic_ids), Attempt.user_id == user_id)
        .order_by(Attempt.submitted_at, Attempt.id)
    ):
        history[event.topic_id].append(
            EventOut(
                attempt_id=event.attempt_id,
                assessed_at=submitted_at,
                score=shown(event.score_after),
            )
        )

    return [
        TopicMasteryOut(
            topic=TopicOut(id=topic.id, label=topic.label),
            score=shown(mastery.score) if mastery else None,
            band=band(mastery.score) if mastery else None,
            evidence_count=mastery.evidence_count if mastery else 0,
            low_confidence=is_low_confidence(mastery.evidence_count if mastery else 0),
            assessed_at=mastery.assessed_at if mastery else None,
            sources=sources[topic.id],
            history=history[topic.id],
        )
        for topic, mastery in topics
    ]


@router.get("/workspaces/{workspace_id}/mastery")
def read_mastery(workspace_id: UUID, user: UserDep, session: SessionDep) -> MasteryListOut:
    owned_workspace(session, user.id, workspace_id)
    return MasteryListOut(items=workspace_mastery(session, user.id, workspace_id))


class QuizSuggestionOut(BaseModel):
    """Ready to send to `POST /workspaces/{id}/quizzes` with the question types."""

    topic_id: UUID
    difficulty: Literal["easy", "medium", "hard"]
    count: int


class RecommendationOut(BaseModel):
    topic: TopicOut
    kind: Kind
    # The evidence behind the recommendation.
    score: float | None
    evidence_count: int
    low_confidence: bool
    assessed_at: datetime | None
    reading: ReadingOut
    quiz: QuizSuggestionOut


class RecommendationListOut(BaseModel):
    items: list[RecommendationOut]


@router.get("/workspaces/{workspace_id}/recommendations")
def read_recommendations(
    workspace_id: UUID, user: UserDep, session: SessionDep
) -> RecommendationListOut:
    owned_workspace(session, user.id, workspace_id)
    # Without a readable source there is nothing to study or to test.
    topics = {
        item.topic.id: item
        for item in workspace_mastery(session, user.id, workspace_id)
        if item.sources
    }
    ranked = rank([TopicState(key, item.score, item.assessed_at) for key, item in topics.items()])
    items = []
    for recommendation in ranked:
        item = topics[recommendation.topic.id]
        items.append(
            RecommendationOut(
                topic=item.topic,
                kind=recommendation.kind,
                score=item.score,
                evidence_count=item.evidence_count,
                low_confidence=item.low_confidence,
                assessed_at=item.assessed_at,
                reading=item.sources[0],
                quiz=QuizSuggestionOut(
                    topic_id=item.topic.id, difficulty=recommendation.difficulty, count=5
                ),
            )
        )
    return RecommendationListOut(items=items)

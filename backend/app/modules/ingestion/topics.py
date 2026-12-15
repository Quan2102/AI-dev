"""Topics of one document, merged by label within its workspace."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.adapters.ai.base import InvalidAIOutput, TopicDraft
from app.core.text import normalized
from app.models import Topic, TopicSource, Workspace

MAX_TOPICS = 12
MAX_LABEL = 80


def validate_topics(drafts: list[TopicDraft], passage_count: int) -> list[TopicDraft]:
    """Drop topics without a usable label or passage."""
    topics = []
    for draft in drafts:
        label = " ".join(draft.label.split())
        sources = [n for n in dict.fromkeys(draft.sources) if 1 <= n <= passage_count]
        if sources and normalized(label) and len(label) <= MAX_LABEL:
            topics.append(TopicDraft(label, sources))
    if not topics:
        raise InvalidAIOutput("no usable topic")
    return topics[:MAX_TOPICS]


def lock_topics(session: Session, workspace_id: UUID) -> None:
    """Adding and removing topics of one workspace must not overlap."""
    session.execute(select(Workspace.id).where(Workspace.id == workspace_id).with_for_update())


def save_topics(
    session: Session, workspace_id: UUID, drafts: list[TopicDraft], chunk_ids: list[UUID]
) -> None:
    lock_topics(session, workspace_id)
    for draft in drafts:
        key = normalized(draft.label)
        session.execute(
            insert(Topic)
            .values(workspace_id=workspace_id, label=draft.label, normalized_label=key)
            .on_conflict_do_nothing()
        )
        topic_id = session.scalar(
            select(Topic.id).where(
                Topic.workspace_id == workspace_id, Topic.normalized_label == key
            )
        )
        session.execute(
            insert(TopicSource)
            .values([{"topic_id": topic_id, "chunk_id": chunk_ids[n - 1]} for n in draft.sources])
            .on_conflict_do_nothing()
        )

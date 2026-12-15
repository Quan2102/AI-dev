from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter
from pydantic import AfterValidator, BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import ServicesDep, SessionDep, UserDep
from app.core.pagination import Cursor, Limit, Page, paginate
from app.core.schemas import StrictModel
from app.models import Question, Quiz, Topic
from app.modules.quiz.generation import Difficulty, QuestionType, QuizOptions, create_quiz
from app.modules.workspaces.service import owned_workspace

router = APIRouter(tags=["quizzes"])


class QuizBody(StrictModel):
    topic_id: UUID | None = None
    difficulty: Difficulty
    count: Annotated[int, Field(ge=5, le=10)]
    types: Annotated[
        list[QuestionType], Field(min_length=1), AfterValidator(lambda items: sorted(set(items)))
    ]


class TopicOut(BaseModel):
    id: UUID
    label: str


class QuizOut(BaseModel):
    """Questions are delivered by an attempt. Nothing here reveals an answer."""

    id: UUID
    workspace_id: UUID
    title: str
    difficulty: Difficulty
    question_count: int
    topics: list[TopicOut]
    created_at: datetime


def quizzes_out(session: Session, quizzes: Sequence[Quiz]) -> list[QuizOut]:
    topics: dict[UUID, list[TopicOut]] = defaultdict(list)
    counts: dict[UUID, int] = defaultdict(int)
    rows = session.execute(
        select(Question.quiz_id, Topic.id, Topic.label, func.count())
        .join(Topic, Topic.id == Question.topic_id)
        .where(Question.quiz_id.in_([quiz.id for quiz in quizzes]))
        .group_by(Question.quiz_id, Topic.id)
        .order_by(Topic.label, Topic.id)
    )
    for quiz_id, topic_id, label, count in rows:
        topics[quiz_id].append(TopicOut(id=topic_id, label=label))
        counts[quiz_id] += count
    return [
        QuizOut(
            id=quiz.id,
            workspace_id=quiz.workspace_id,
            title=quiz.title,
            difficulty=quiz.difficulty,
            question_count=counts[quiz.id],
            topics=topics[quiz.id],
            created_at=quiz.created_at,
        )
        for quiz in quizzes
    ]


@router.get("/workspaces/{workspace_id}/quizzes")
def list_quizzes(
    workspace_id: UUID, user: UserDep, session: SessionDep, cursor: Cursor = None, limit: Limit = 20
) -> Page[QuizOut]:
    owned_workspace(session, user.id, workspace_id)
    query = select(Quiz).where(Quiz.workspace_id == workspace_id)
    rows, next_cursor = paginate(session, query, Quiz, cursor, limit)
    return Page(items=quizzes_out(session, rows), next_cursor=next_cursor)


@router.post("/workspaces/{workspace_id}/quizzes", status_code=201)
def generate_quiz(
    workspace_id: UUID, body: QuizBody, user: UserDep, services: ServicesDep
) -> QuizOut:
    options = QuizOptions(body.topic_id, body.difficulty, body.count, tuple(body.types))
    quiz = create_quiz(services, user.id, workspace_id, options)
    with services.database.session() as session:
        return quizzes_out(session, [quiz])[0]

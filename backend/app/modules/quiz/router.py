from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Response
from pydantic import AfterValidator, BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import IdempotencyKey, ServicesDep, SessionDep, UserDep
from app.core.pagination import Cursor, Limit, Page, paginate
from app.core.schemas import StrictModel
from app.models import Attempt, Chunk, Document, Question, QuestionSource, Quiz, Topic
from app.modules.chat.grounding import excerpt
from app.modules.quiz import attempts
from app.modules.quiz.generation import Difficulty, QuestionType, QuizOptions, create_quiz
from app.modules.retrieval.citations import CitationOut, citation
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


class AttemptSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    state: Literal["in_progress", "submitted"]
    started_at: datetime
    submitted_at: datetime | None
    score: float | None


class QuizOut(BaseModel):
    """Questions are delivered by an attempt. Nothing here reveals an answer."""

    id: UUID
    workspace_id: UUID
    title: str
    difficulty: Difficulty
    question_count: int
    topics: list[TopicOut]
    created_at: datetime
    # Newest first.
    attempts: list[AttemptSummaryOut]


class OptionOut(BaseModel):
    id: str
    text: str


class QuestionOut(BaseModel):
    id: UUID
    type: QuestionType
    topic: TopicOut
    prompt: str
    options: list[OptionOut]
    response: str | None
    # Null until the attempt is submitted.
    correct_answer: str | None = None
    correct: bool | None = None
    explanation: str | None = None
    citations: list[CitationOut] | None = None


class AttemptOut(AttemptSummaryOut):
    quiz_id: UUID
    workspace_id: UUID
    title: str
    difficulty: Difficulty
    questions: list[QuestionOut]


class AnswersBody(StrictModel):
    answers: Annotated[
        dict[UUID, Annotated[str, Field(max_length=10)] | None], Field(max_length=10)
    ]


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
    history: dict[UUID, list[AttemptSummaryOut]] = defaultdict(list)
    for attempt in session.scalars(
        select(Attempt)
        .where(Attempt.quiz_id.in_([quiz.id for quiz in quizzes]))
        .order_by(Attempt.started_at.desc(), Attempt.id)
    ):
        history[attempt.quiz_id].append(AttemptSummaryOut.model_validate(attempt))
    return [
        QuizOut(
            id=quiz.id,
            workspace_id=quiz.workspace_id,
            title=quiz.title,
            difficulty=quiz.difficulty,
            question_count=counts[quiz.id],
            topics=topics[quiz.id],
            created_at=quiz.created_at,
            attempts=history[quiz.id],
        )
        for quiz in quizzes
    ]


def _review_citations(session: Session, questions: list[Question]) -> dict[UUID, list[CitationOut]]:
    explanations = {question.id: question.explanation for question in questions}
    citations: dict[UUID, list[CitationOut]] = defaultdict(list)
    rows = session.execute(
        select(QuestionSource.question_id, Chunk, Document)
        .join(Chunk, Chunk.id == QuestionSource.chunk_id)
        .join(Document, Document.id == Chunk.document_id)
        .where(QuestionSource.question_id.in_(explanations))
        .order_by(Document.id, Chunk.ordinal)
    )
    for question_id, chunk, document in rows:
        quote = excerpt(chunk.text, explanations[question_id])
        found = citations[question_id]
        found.append(citation(len(found) + 1, chunk, document, quote))
    return citations


def attempt_out(session: Session, attempt: Attempt) -> AttemptOut:
    quiz = session.get_one(Quiz, attempt.quiz_id)
    questions = attempts.questions_of(session, quiz.id)
    answers = attempts.responses_of(session, attempt.id)
    labels = dict(
        session.execute(
            select(Topic.id, Topic.label).where(Topic.id.in_([q.topic_id for q in questions]))
        ).all()
    )
    # The only place that may reveal the key, and only after grading.
    submitted = attempt.state == "submitted"
    citations = _review_citations(session, questions) if submitted else {}
    items = []
    for question in questions:
        answer = answers.get(question.id)
        item = QuestionOut(
            id=question.id,
            type=question.type,
            topic=TopicOut(id=question.topic_id, label=labels[question.topic_id]),
            prompt=question.prompt,
            options=[OptionOut(**option) for option in question.options_json],
            response=answer.response if answer else None,
        )
        if submitted:
            item.correct_answer = question.correct_answer
            item.correct = bool(answer and answer.correct)
            item.explanation = question.explanation
            item.citations = citations[question.id]
        items.append(item)
    return AttemptOut(
        **AttemptSummaryOut.model_validate(attempt).model_dump(),
        quiz_id=quiz.id,
        workspace_id=quiz.workspace_id,
        title=quiz.title,
        difficulty=quiz.difficulty,
        questions=items,
    )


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
    workspace_id: UUID,
    body: QuizBody,
    user: UserDep,
    services: ServicesDep,
    idempotency_key: IdempotencyKey = None,
) -> QuizOut:
    options = QuizOptions(body.topic_id, body.difficulty, body.count, tuple(body.types))
    quiz = create_quiz(services, user.id, workspace_id, options, idempotency_key)
    with services.database.session() as session:
        return quizzes_out(session, [quiz])[0]


@router.post("/quizzes/{quiz_id}/attempts", status_code=201)
def start_attempt(
    quiz_id: UUID, user: UserDep, session: SessionDep, response: Response
) -> AttemptOut:
    attempt, created = attempts.start_attempt(session, user.id, quiz_id)
    if not created:
        response.status_code = 200
    return attempt_out(session, attempt)


@router.get("/attempts/{attempt_id}")
def read_attempt(attempt_id: UUID, user: UserDep, session: SessionDep) -> AttemptOut:
    return attempt_out(session, attempts.owned_attempt(session, user.id, attempt_id))


@router.patch("/attempts/{attempt_id}")
def save_answers(
    attempt_id: UUID, body: AnswersBody, user: UserDep, session: SessionDep
) -> AttemptOut:
    attempt = attempts.save_answers(session, user.id, attempt_id, body.answers)
    return attempt_out(session, attempt)


@router.post("/attempts/{attempt_id}/submit")
def submit_attempt(attempt_id: UUID, user: UserDep, session: SessionDep) -> AttemptOut:
    return attempt_out(session, attempts.submit_attempt(session, user.id, attempt_id))

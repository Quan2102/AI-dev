"""Build a quiz from the passages behind one topic, or behind all topics of a workspace."""

import random
from collections import defaultdict
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.ai.base import Passage, QuizRequest
from app.core.container import Services
from app.core.errors import AppError, not_found
from app.models import Chunk, Document, Question, QuestionSource, Quiz, Topic, TopicSource
from app.modules.auth.service import require_consent
from app.modules.generation import generate
from app.modules.quiz.validation import QuizRules, validate_quiz
from app.modules.retrieval.service import require_ready_documents
from app.modules.retrieval.sources import lock_sources
from app.modules.usage.service import Replay, begin_or_replay
from app.modules.workspaces.service import owned_workspace

Difficulty = Literal["easy", "medium", "hard"]
QuestionType = Literal["mcq", "true_false"]

MAX_PASSAGES = 20
MAX_AVOIDED = 40
WORDS_PER_QUESTION = 8


@dataclass(frozen=True)
class QuizOptions:
    topic_id: UUID | None
    difficulty: Difficulty
    count: int
    types: tuple[QuestionType, ...]


def _select_passages(
    session: Session, workspace_id: UUID, topic_id: UUID | None
) -> tuple[list[Topic], list[Chunk], list[set[int]]]:
    """Take passages from each topic in turn, so a large topic does not crowd out the rest."""
    query = (
        select(Topic, Chunk)
        .join(TopicSource, TopicSource.topic_id == Topic.id)
        .join(Chunk, Chunk.id == TopicSource.chunk_id)
        .join(Document, Document.id == Chunk.document_id)
        .where(Topic.workspace_id == workspace_id, Document.status == "ready")
        .order_by(Topic.id, Chunk.document_id, Chunk.ordinal)
    )
    if topic_id:
        query = query.where(Topic.id == topic_id)
    by_topic: dict[Topic, list[Chunk]] = defaultdict(list)
    for topic, chunk in session.execute(query):
        by_topic[topic].append(chunk)

    queues = [random.sample(chunks, len(chunks)) for chunks in by_topic.values()]
    random.shuffle(queues)
    chosen: dict[UUID, Chunk] = {}
    while any(queues) and len(chosen) < MAX_PASSAGES:
        for queue in queues:
            if queue and len(chosen) < MAX_PASSAGES:
                chunk = queue.pop()
                chosen[chunk.id] = chunk
    topics = [topic for topic, chunks in by_topic.items() if any(c.id in chosen for c in chunks)]
    passage_topics = [
        {number for number, topic in enumerate(topics, start=1) if chunk in by_topic[topic]}
        for chunk in chosen.values()
    ]
    return topics, list(chosen.values()), passage_topics


def create_quiz(
    services: Services,
    user_id: UUID,
    workspace_id: UUID,
    options: QuizOptions,
    key: str | None = None,
) -> Quiz:
    with services.database.session() as session:
        owned_workspace(session, user_id, workspace_id)
        locale = require_consent(session, user_id).locale
        if options.topic_id:
            topic = session.get(Topic, options.topic_id)
            if topic is None or topic.workspace_id != workspace_id:
                raise not_found()
    require_ready_documents(services, workspace_id)

    with services.database.session() as session:
        topics, chunks, passage_topics = _select_passages(session, workspace_id, options.topic_id)
        if sum(len(chunk.text.split()) for chunk in chunks) < WORDS_PER_QUESTION * options.count:
            raise AppError(409, "not_enough_content", "The documents are too short for this quiz")
        avoid = session.scalars(
            select(Question.prompt)
            .join(Quiz)
            .where(Question.topic_id.in_([topic.id for topic in topics]))
            .order_by(Quiz.created_at.desc(), Question.ordinal)
            .limit(MAX_AVOIDED)
        ).all()

    request = QuizRequest(
        topics=[topic.label for topic in topics],
        passage_topics=passage_topics,
        difficulty=options.difficulty,
        count=options.count,
        types=options.types,
        avoid=list(avoid),
    )
    rules = QuizRules(options.count, options.types, passage_topics, locale)
    passages = [Passage(chunk.text, chunk.section) for chunk in chunks]
    run = begin_or_replay(services, user_id, "quiz", key=key, target=workspace_id)
    if isinstance(run, Replay):
        with services.database.session() as session:
            stored = session.get(Quiz, run.resource_id)
        if stored is None:
            raise not_found()
        return stored

    with run:
        questions = generate(
            lambda: run.services.ai.quiz(passages, request, locale=locale),
            lambda drafts: validate_quiz(drafts, rules),
        )

        with services.database.session() as session:
            owned_workspace(session, user_id, workspace_id)
            lock_sources(session, {chunks[n - 1].id for item in questions for n in item.sources})
            quiz = Quiz(
                workspace_id=workspace_id,
                title=topics[0].label if options.topic_id else "",
                difficulty=options.difficulty,
            )
            session.add(quiz)
            session.flush()
            session.refresh(quiz)
            for ordinal, item in enumerate(questions, start=1):
                question = Question(
                    quiz_id=quiz.id,
                    topic_id=topics[item.topic - 1].id,
                    ordinal=ordinal,
                    type=item.type,
                    prompt=item.prompt,
                    options_json=item.options,
                    correct_answer=item.correct_answer,
                    explanation=item.explanation,
                    fingerprint=item.fingerprint,
                )
                session.add(question)
                session.flush()
                session.add_all(
                    QuestionSource(question_id=question.id, chunk_id=chunks[n - 1].id)
                    for n in item.sources
                )
            run.complete(session, quiz.id)
    return quiz

"""Topic scores: a transparent heuristic, not a validated measure of ability (PRD section 5)."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import Answer, Attempt, Mastery, MasteryEvent, Question, Quiz

Band = Literal["needs_review", "developing", "strong"]

WEIGHTS = {"easy": 1.0, "medium": 1.5, "hard": 2.0}
KEPT = 0.7
CONFIDENT_EVIDENCE = 5


@dataclass(frozen=True)
class Result:
    correct: bool
    difficulty: str


def topic_accuracy(results: list[Result]) -> float:
    total = sum(WEIGHTS[result.difficulty] for result in results)
    return sum(WEIGHTS[result.difficulty] for result in results if result.correct) / total


def next_score(old: float | None, accuracy: float) -> float:
    new = accuracy * 100
    return new if old is None else KEPT * old + (1 - KEPT) * new


def shown(score: float) -> float:
    return round(score, 1)


def band(score: float | None) -> Band | None:
    """None means unknown, which is different from a score of zero."""
    if score is None:
        return None
    visible = shown(score)
    if visible < 50:
        return "needs_review"
    return "developing" if visible < 80 else "strong"


def is_low_confidence(evidence_count: int) -> bool:
    return evidence_count < CONFIDENT_EVIDENCE


def record_attempt(session: Session, attempt: Attempt, topic_ids: Iterable[UUID] = ()) -> None:
    """Apply one submitted attempt, optionally only to some topics.

    The caller holds the learner's row lock, so two attempts never read the same old score.
    The primary key of `mastery_events` rejects a second update for the same attempt.
    """
    query = (
        select(Question.topic_id, Answer.correct, Quiz.difficulty)
        .join(Question, Question.id == Answer.question_id)
        .join(Quiz, Quiz.id == Question.quiz_id)
        .where(Answer.attempt_id == attempt.id)
    )
    if wanted := list(topic_ids):
        query = query.where(Question.topic_id.in_(wanted))
    results: dict[UUID, list[Result]] = defaultdict(list)
    for topic_id, correct, difficulty in session.execute(query):
        results[topic_id].append(Result(bool(correct), difficulty))

    for topic_id, answers in results.items():
        evidence = _distinct_questions(session, attempt.user_id, topic_id, until=attempt)
        mastery = session.get(Mastery, (attempt.user_id, topic_id))
        before = mastery.score if mastery else None
        after = next_score(before, topic_accuracy(answers))
        if mastery is None:
            mastery = Mastery(user_id=attempt.user_id, topic_id=topic_id)
        mastery.score = after
        mastery.evidence_count = evidence
        mastery.assessed_at = attempt.submitted_at
        session.add(mastery)
        session.add(
            MasteryEvent(
                attempt_id=attempt.id, topic_id=topic_id, score_before=before, score_after=after
            )
        )
        session.flush()


def _distinct_questions(session: Session, user_id: UUID, topic_id: UUID, *, until: Attempt) -> int:
    """Repeating a question does not add evidence."""
    return (
        session.scalar(
            select(func.count(Question.fingerprint.distinct()))
            .join(Answer, Answer.question_id == Question.id)
            .join(Attempt, Attempt.id == Answer.attempt_id)
            .where(
                Attempt.user_id == user_id,
                Attempt.state == "submitted",
                Attempt.submitted_at <= until.submitted_at,
                Question.topic_id == topic_id,
            )
        )
        or 0
    )


def recompute(session: Session, user_id: UUID, topic_ids: Iterable[UUID]) -> None:
    """Rebuild the scores of some topics after the quizzes behind them changed."""
    affected = list(topic_ids)
    if not affected:
        return
    session.execute(
        delete(Mastery).where(Mastery.user_id == user_id, Mastery.topic_id.in_(affected))
    )
    session.execute(delete(MasteryEvent).where(MasteryEvent.topic_id.in_(affected)))
    session.expire_all()
    attempts = session.scalars(
        select(Attempt)
        .where(
            Attempt.user_id == user_id,
            Attempt.state == "submitted",
            Attempt.quiz_id.in_(select(Question.quiz_id).where(Question.topic_id.in_(affected))),
        )
        .order_by(Attempt.submitted_at, Attempt.id)
    ).all()
    for attempt in attempts:
        record_attempt(session, attempt, affected)

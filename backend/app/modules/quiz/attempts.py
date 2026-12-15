"""Start, resume, save and grade attempts. The answer key never leaves the server early."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.errors import AppError, not_found
from app.models import Answer, Attempt, Question, Quiz, Workspace
from app.modules.learning.mastery import record_attempt
from app.modules.workspaces.service import lock_owner


def questions_of(session: Session, quiz_id: UUID) -> list[Question]:
    return list(
        session.scalars(
            select(Question).where(Question.quiz_id == quiz_id).order_by(Question.ordinal)
        )
    )


def responses_of(session: Session, attempt_id: UUID) -> dict[UUID, Answer]:
    answers = session.scalars(select(Answer).where(Answer.attempt_id == attempt_id))
    return {answer.question_id: answer for answer in answers}


def owned_attempt(
    session: Session, user_id: UUID, attempt_id: UUID, *, lock: bool = False
) -> Attempt:
    query = select(Attempt).where(Attempt.id == attempt_id, Attempt.user_id == user_id)
    attempt = session.scalar(query.with_for_update() if lock else query)
    if attempt is None:
        raise not_found()
    return attempt


def _open_attempt(session: Session, user_id: UUID, attempt_id: UUID) -> Attempt:
    """Lock the attempt, so saving and submitting cannot overlap."""
    attempt = owned_attempt(session, user_id, attempt_id, lock=True)
    if attempt.state != "in_progress":
        raise AppError(409, "already_submitted", "This attempt has been submitted")
    return attempt


def start_attempt(session: Session, user_id: UUID, quiz_id: UUID) -> tuple[Attempt, bool]:
    """Return the open attempt, or a new one. The flag tells whether it was created."""
    owned = select(Quiz.id).join(Workspace).where(Quiz.id == quiz_id, Workspace.owner_id == user_id)
    if session.scalar(owned) is None:
        raise not_found()
    created = session.scalar(
        insert(Attempt)
        .values(quiz_id=quiz_id, user_id=user_id, state="in_progress")
        .on_conflict_do_nothing(
            index_elements=["quiz_id", "user_id"], index_where=text("state = 'in_progress'")
        )
        .returning(Attempt.id)
    )
    attempt = session.scalars(
        select(Attempt).where(
            Attempt.quiz_id == quiz_id,
            Attempt.user_id == user_id,
            Attempt.state == "in_progress",
        )
    ).one()
    return attempt, created is not None


def save_answers(
    session: Session, user_id: UUID, attempt_id: UUID, answers: dict[UUID, str | None]
) -> Attempt:
    attempt = _open_attempt(session, user_id, attempt_id)
    options = {
        question.id: {option["id"] for option in question.options_json}
        for question in questions_of(session, attempt.quiz_id)
    }
    for question_id, response in answers.items():
        allowed = options.get(question_id)
        if allowed is None or (response is not None and response not in allowed):
            raise AppError(422, "invalid_answer", "The answer does not belong to this quiz")
        statement = insert(Answer).values(
            attempt_id=attempt_id, question_id=question_id, response=response
        )
        session.execute(
            statement.on_conflict_do_update(
                index_elements=["attempt_id", "question_id"], set_={"response": response}
            )
        )
    return attempt


def submit_attempt(session: Session, user_id: UUID, attempt_id: UUID) -> Attempt:
    """Grade and update mastery once, in one transaction. A blank answer counts as wrong."""
    # Taken before the attempt lock, in the same order as document deletion.
    lock_owner(session, user_id)
    attempt = _open_attempt(session, user_id, attempt_id)
    questions = questions_of(session, attempt.quiz_id)
    answers = responses_of(session, attempt_id)
    right = 0
    for question in questions:
        answer = answers.get(question.id)
        if answer is None:
            answer = Answer(attempt_id=attempt_id, question_id=question.id, response=None)
            session.add(answer)
        answer.correct = answer.response == question.correct_answer
        right += answer.correct
    attempt.state = "submitted"
    attempt.submitted_at = datetime.now(UTC)
    attempt.score = round(100 * right / len(questions), 1)
    session.flush()
    record_attempt(session, attempt)
    return attempt

"""Daily AI quotas and idempotent generation requests.

One call to the provider is one unit, including every retry. `begin` reserves the calls that a
request needs before any work starts. Used units stay counted even when the provider fails;
only units that never reached the provider are released.

Every transaction here touches rows in the same order: event, learner counter, global counter.
"""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from types import TracebackType
from typing import Literal, Self
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.adapters.ai.base import (
    AIProvider,
    AnswerDraft,
    Passage,
    ProviderUnavailable,
    QuestionDraft,
    QuizRequest,
    SectionDraft,
    TopicDraft,
    Turn,
)
from app.core.config import Settings
from app.core.container import Services
from app.core.errors import AppError
from app.models import DailyUsage, UsageEvent

logger = logging.getLogger("studyflow.usage")

Operation = Literal["chat", "summary", "quiz", "ingestion"]

GLOBAL = "global"
GENERATION = "generation"
EMBEDDING = "embedding"
# Longer than any request can run. After a crash the calls may have happened, so they count.
STALE_AFTER = timedelta(minutes=15)
RETRY_DELAYS = (2.0, 4.0)


def utc_now() -> datetime:
    return datetime.now(UTC)


def next_reset(now: datetime) -> datetime:
    return datetime.combine(now.date() + timedelta(days=1), datetime.min.time(), UTC)


def user_scope(user_id: UUID) -> str:
    return f"user:{user_id}"


def _exceeded(scope: str) -> AppError:
    now = utc_now()
    wait = int((next_reset(now) - now).total_seconds()) + 1
    if scope == GLOBAL:
        return AppError(
            429, "service_quota_exceeded", "The shared daily limit is reached", retry_after=wait
        )
    return AppError(429, "quota_exceeded", "Your daily limit is reached", retry_after=wait)


def _take(
    session: Session,
    scope: str,
    day: date,
    operation: str,
    limit: int,
    *,
    reserved: int = 0,
    consumed: int = 0,
) -> None:
    """Add units in one conditional statement, so concurrent requests cannot pass the limit."""
    units = reserved + consumed
    added = None
    if units <= limit:
        added = session.scalar(
            insert(DailyUsage)
            .values(
                scope=scope, date=day, operation=operation, reserved=reserved, consumed=consumed
            )
            .on_conflict_do_update(
                index_elements=[DailyUsage.scope, DailyUsage.date, DailyUsage.operation],
                set_={
                    "reserved": DailyUsage.reserved + reserved,
                    "consumed": DailyUsage.consumed + consumed,
                },
                where=DailyUsage.reserved + DailyUsage.consumed + units <= limit,
            )
            .returning(DailyUsage.scope)
        )
    if added is None:
        raise _exceeded(scope)


def _take_generation(
    session: Session, settings: Settings, user_id: UUID, day: date, units: int
) -> None:
    for scope, limit in (
        (user_scope(user_id), settings.user_daily_generation_limit),
        (GLOBAL, settings.global_daily_generation_limit),
    ):
        _take(session, scope, day, GENERATION, limit, reserved=units)


def _settle(session: Session, scope: str, day: date, *, reserved: int, used: int) -> None:
    session.execute(
        update(DailyUsage)
        .where(
            DailyUsage.scope == scope,
            DailyUsage.date == day,
            DailyUsage.operation == GENERATION,
        )
        .values(reserved=DailyUsage.reserved - reserved, consumed=DailyUsage.consumed + used)
    )


def _count_abandoned(session: Session) -> None:
    """Reservations of a process that died count as used."""
    stale = session.scalars(
        select(UsageEvent)
        .where(UsageEvent.status == "reserved", UsageEvent.created_at <= utc_now() - STALE_AFTER)
        .order_by(UsageEvent.user_id)
        .with_for_update(skip_locked=True)
    ).all()
    for event in stale:
        event.status = "consumed"
    for scope_of in (lambda event: user_scope(event.user_id), lambda _: GLOBAL):
        for event in stale:
            day = event.created_at.astimezone(UTC).date()
            _settle(session, scope_of(event), day, reserved=event.units, used=event.units)


class Run:
    """One reserved request. Leaving the `with` block settles what was really used."""

    def __init__(
        self, services: Services, event_id: UUID, user_id: UUID, day: date, units: int
    ) -> None:
        self._database = services.database
        self._settings = services.settings
        self._event_id = event_id
        self._user_id = user_id
        self._day = day
        self._reserved = units
        self._used = 0
        self._settled = False
        self.services = replace(services, ai=MeteredAI(services.ai, self))

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if not self._settled:
            with self._database.session() as session:
                self._finish(session, None)

    def complete(self, session: Session, resource_id: UUID) -> None:
        """Record the result in the transaction that stores it. Call this last."""
        self._finish(session, resource_id)
        self._settled = True

    def _finish(self, session: Session, resource_id: UUID | None) -> None:
        event = session.scalar(
            select(UsageEvent).where(UsageEvent.id == self._event_id).with_for_update()
        )
        if event is None:
            return  # The account was deleted meanwhile.
        event.resource_id = resource_id
        if event.status != "reserved":
            return  # Counted as abandoned already.
        event.status = "consumed" if self._used else "released"
        event.units = self._used
        session.flush()
        for scope in (user_scope(self._user_id), GLOBAL):
            _settle(session, scope, self._day, reserved=self._reserved, used=self._used)

    def before_generation(self) -> None:
        if self._used == self._reserved:
            self._extend()
        self._used += 1

    def _extend(self) -> None:
        with self._database.session() as session:
            event = session.scalar(
                select(UsageEvent).where(UsageEvent.id == self._event_id).with_for_update()
            )
            if event is None or event.status != "reserved":
                raise AppError(503, "request_expired", "The request took too long. Try again.")
            event.units += 1
            session.flush()
            _take_generation(session, self._settings, self._user_id, self._day, 1)
        self._reserved += 1

    def before_embedding(self) -> None:
        """Embedding has only a global limit and is never released."""
        limit = self._settings.global_daily_embedding_limit
        with self._database.session() as session:
            _take(session, GLOBAL, utc_now().date(), EMBEDDING, limit, consumed=1)


@dataclass(frozen=True)
class Replay:
    """The request with this key has finished. Return what it stored."""

    resource_id: UUID


def begin(
    services: Services,
    user_id: UUID,
    operation: Operation,
    *,
    units: int = 1,
    key: str | None = None,
    target: UUID | None = None,
) -> Run:
    """Reserve `units` generation calls or raise 429 before any provider call."""
    run = begin_or_replay(services, user_id, operation, units=units, key=key, target=target)
    if isinstance(run, Replay):
        raise AppError(409, "already_completed", "This request has already finished")
    return run


def begin_or_replay(
    services: Services,
    user_id: UUID,
    operation: Operation,
    *,
    units: int = 1,
    key: str | None = None,
    target: UUID | None = None,
) -> Run | Replay:
    with services.database.session() as session:
        _count_abandoned(session)
    now = utc_now()
    # A key only identifies a repeat of the same request, so it is bound to its target.
    stored_key = f"{target}:{key}" if key else None
    with services.database.session() as session:
        values = {"units": units, "status": "reserved", "created_at": now}
        event_id = session.scalar(
            insert(UsageEvent)
            .values(user_id=user_id, operation=operation, idempotency_key=stored_key, **values)
            .on_conflict_do_nothing()
            .returning(UsageEvent.id)
        )
        if event_id is None:
            event = session.scalars(
                select(UsageEvent)
                .where(
                    UsageEvent.user_id == user_id,
                    UsageEvent.operation == operation,
                    UsageEvent.idempotency_key == stored_key,
                )
                .with_for_update()
            ).one()
            if event.resource_id:
                return Replay(event.resource_id)
            if event.status == "reserved":
                raise AppError(
                    409, "request_in_progress", "This request is still running", retry_after=5
                )
            # The earlier try failed. Its used units are already in the counters.
            event.units, event.status, event.created_at = units, "reserved", now
            session.flush()
            event_id = event.id
        _take_generation(session, services.settings, user_id, now.date(), units)
    return Run(services, event_id, user_id, now.date(), units)


class MeteredAI:
    """Counts every provider call before it is made and retries short outages."""

    def __init__(self, provider: AIProvider, run: Run) -> None:
        self._provider = provider
        self._run = run
        self.embedding_model = provider.embedding_model
        self.min_similarity = provider.min_similarity

    def _call[Result](self, count: Callable[[], None], call: Callable[[], Result]) -> Result:
        count()
        for delay in RETRY_DELAYS:
            try:
                return call()
            except ProviderUnavailable as exc:
                if not exc.transient:
                    raise
                time.sleep(delay)
                try:
                    count()
                except AppError:
                    logger.warning("no retry: quota used up or request expired")
                    raise exc from None
        return call()

    def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]:
        return self._call(
            self._run.before_embedding, lambda: self._provider.embed(texts, query=query)
        )

    def answer(
        self, question: str, passages: list[Passage], *, history: list[Turn], locale: str
    ) -> AnswerDraft:
        return self._call(
            self._run.before_generation,
            lambda: self._provider.answer(question, passages, history=history, locale=locale),
        )

    def summarize(self, passages: list[Passage], *, mode: str, locale: str) -> list[SectionDraft]:
        return self._call(
            self._run.before_generation,
            lambda: self._provider.summarize(passages, mode=mode, locale=locale),
        )

    def topics(self, passages: list[Passage], *, locale: str) -> list[TopicDraft]:
        return self._call(
            self._run.before_generation, lambda: self._provider.topics(passages, locale=locale)
        )

    def quiz(
        self, passages: list[Passage], request: QuizRequest, *, locale: str
    ) -> list[QuestionDraft]:
        return self._call(
            self._run.before_generation,
            lambda: self._provider.quiz(passages, request, locale=locale),
        )


@dataclass(frozen=True)
class Quota:
    limit: int
    used: int
    remaining: int
    resets_at: datetime


def read_quota(session: Session, settings: Settings, user_id: UUID) -> Quota:
    now = utc_now()
    row = session.get(DailyUsage, (user_scope(user_id), now.date(), GENERATION))
    used = row.reserved + row.consumed if row else 0
    limit = settings.user_daily_generation_limit
    return Quota(limit, used, max(0, limit - used), next_reset(now))

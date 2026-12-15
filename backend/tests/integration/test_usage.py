"""Quotas hold under concurrency, failure, retries and replays."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select, update

from app.adapters.ai.base import AnswerDraft, InvalidAIOutput, provider_unavailable
from app.core.container import Services
from app.core.errors import AppError
from app.models import DailyUsage, UsageEvent
from app.modules.jobs.worker import run_next_job
from app.modules.usage import service as usage
from tests.conftest import User
from tests.integration.test_chat import conversation
from tests.integration.test_documents import upload, workspace
from tests.integration.test_ingestion import drain
from tests.integration.test_quizzes import generate
from tests.integration.test_summaries import summarize

QUESTION = "Khóa công khai RSA gồm những gì?"
TEXT = "\n\n".join(
    [
        "Khóa công khai RSA gồm số mũ e và modulus n.",
        "Khóa bí mật RSA gồm số mũ d và phải được giữ kín.",
        "Hàm băm mật mã tạo ra giá trị băm có độ dài cố định.",
        "Chữ ký số được tạo bằng khóa bí mật của người gửi.",
        "Người nhận kiểm tra chữ ký bằng khóa công khai của người gửi.",
        "Mã hóa đối xứng dùng chung một khóa cho cả hai chiều.",
        "AES xử lý dữ liệu theo từng khối dài 128 bit.",
    ]
).encode()


@pytest.fixture(autouse=True)
def no_delay(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(usage, "RETRY_DELAYS", (0, 0))


@pytest.fixture
def room(an: User, services: Services) -> dict[str, str]:
    workspace_id = workspace(an)
    document = upload(an, workspace_id, data=TEXT).json()["document"]
    drain(services)
    with services.database.session() as session:
        session.query(DailyUsage).delete()
        session.query(UsageEvent).delete()
    return {
        "workspace": workspace_id,
        "document": document["id"],
        "conversation": conversation(an, workspace_id),
    }


def user_id(user: User) -> UUID:
    return UUID(user.get("/me").json()["user_id"])


def counters(services: Services, scope: str = "global", operation: str = "generation"):
    """(reserved, consumed) over all days."""
    with services.database.session() as session:
        rows = session.scalars(
            select(DailyUsage).where(DailyUsage.scope == scope, DailyUsage.operation == operation)
        ).all()
        return sum(row.reserved for row in rows), sum(row.consumed for row in rows)


def ask(user: User, room: dict[str, str], key: str | None = None, text: str = QUESTION):
    return user.post(
        f"/conversations/{room['conversation']}/messages",
        json={"text": text},
        headers={"Idempotency-Key": key} if key else {},
    )


@pytest.mark.parametrize("limit", ["user_daily_generation_limit", "global_daily_generation_limit"])
def test_concurrent_reservations_never_pass_the_limit(an: User, services: Services, limit: str):
    setattr(services.settings, limit, 5)
    owner = user_id(an)

    def attempt(_: int) -> int:
        try:
            usage.begin(services, owner, "chat")
        except AppError as exc:
            return exc.status
        return 201

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(attempt, range(24)))
    assert sorted(results) == [201] * 5 + [429] * 19
    assert counters(services) == (5, 0)
    assert counters(services, f"user:{owner}") == (5, 0)


def test_the_limit_is_enforced_before_the_provider_is_called(
    an: User, room: dict[str, str], services: Services, monkeypatch: pytest.MonkeyPatch
):
    services.settings.user_daily_generation_limit = 1
    assert ask(an, room).status_code == 201

    def forbidden(*_: object, **__: object) -> None:
        raise AssertionError("provider called")

    for method in ("embed", "answer", "summarize", "quiz"):
        monkeypatch.setattr(services.ai, method, forbidden)
    for response in (
        ask(an, room),
        summarize(an, room["document"]),
        generate(an, room["workspace"], count=5),
    ):
        assert response.status_code == 429
        assert response.json()["code"] == "quota_exceeded"
        assert 0 < int(response.headers["retry-after"]) <= 24 * 3600


def test_the_shared_limit_has_its_own_code(an: User, room: dict[str, str], services: Services):
    services.settings.global_daily_generation_limit = 0
    assert ask(an, room).json()["code"] == "service_quota_exceeded"
    # The learner's own allowance is untouched.
    assert an.get("/me").json()["quota"]["used"] == 0


def test_each_learner_has_a_separate_allowance(
    an: User, binh: User, room: dict[str, str], services: Services
):
    services.settings.user_daily_generation_limit = 1
    assert ask(an, room).status_code == 201
    assert an.get("/me").json()["quota"]["remaining"] == 0
    assert binh.get("/me").json()["quota"]["remaining"] == 1


def test_a_successful_answer_costs_one_call(an: User, room: dict[str, str], services: Services):
    assert ask(an, room).status_code == 201
    assert counters(services) == (0, 1)
    assert counters(services, operation="embedding") == (0, 1)
    quota = an.get("/me").json()["quota"]
    assert (quota["limit"], quota["used"], quota["remaining"]) == (20, 1, 19)
    assert datetime.fromisoformat(quota["resets_at"]) > datetime.now(UTC)


def test_a_failed_provider_call_stays_counted(
    an: User, room: dict[str, str], services: Services, monkeypatch: pytest.MonkeyPatch
):
    def down(*_: object, **__: object) -> None:
        raise provider_unavailable()

    monkeypatch.setattr(services.ai, "answer", down)
    assert ask(an, room).status_code == 503
    assert counters(services) == (0, 1)


def test_every_retry_is_counted(
    an: User, room: dict[str, str], services: Services, monkeypatch: pytest.MonkeyPatch
):
    def broken(*_: object, **__: object) -> None:
        raise InvalidAIOutput("bad")

    monkeypatch.setattr(services.ai, "answer", broken)
    assert ask(an, room).json()["code"] == "ai_invalid_output"
    assert counters(services) == (0, 2)


def test_a_short_outage_is_retried_and_each_try_is_counted(
    an: User, room: dict[str, str], services: Services, monkeypatch: pytest.MonkeyPatch
):
    original, calls = services.ai.answer, []

    def flaky(*args: object, **options: object) -> AnswerDraft:
        calls.append(1)
        if len(calls) < 3:
            raise provider_unavailable(transient=True)
        return original(*args, **options)

    monkeypatch.setattr(services.ai, "answer", flaky)
    assert ask(an, room).status_code == 201
    assert len(calls) == 3
    assert counters(services) == (0, 3)


def test_retries_stop_at_the_limit(
    an: User, room: dict[str, str], services: Services, monkeypatch: pytest.MonkeyPatch
):
    services.settings.user_daily_generation_limit = 2
    calls = []

    def down(*_: object, **__: object) -> None:
        calls.append(1)
        raise provider_unavailable(transient=True)

    monkeypatch.setattr(services.ai, "answer", down)
    response = ask(an, room)
    assert (response.status_code, response.json()["code"]) == (503, "ai_unavailable")
    assert len(calls) == 2
    assert counters(services) == (0, 2)


def test_work_that_never_reaches_generation_is_free(
    an: User, room: dict[str, str], services: Services
):
    assert ask(an, room, text="zzz qqq xxx").json()["answer"]["status"] == "abstained"
    empty = workspace(an, "Trống")
    assert generate(an, empty).status_code == 409
    assert counters(services) == (0, 0)


def test_a_new_day_gives_a_new_allowance(
    an: User, room: dict[str, str], services: Services, monkeypatch: pytest.MonkeyPatch
):
    services.settings.user_daily_generation_limit = 1
    assert ask(an, room).status_code == 201
    assert ask(an, room).status_code == 429
    tomorrow = datetime.now(UTC) + timedelta(days=1)
    monkeypatch.setattr(usage, "utc_now", lambda: tomorrow)
    assert ask(an, room).status_code == 201


def test_repeating_a_key_returns_the_stored_result_for_free(
    an: User, room: dict[str, str], services: Services
):
    requests = [
        lambda: ask(an, room, "k1"),
        lambda: an.post(
            f"/documents/{room['document']}/summaries",
            json={"mode": "quick"},
            headers={"Idempotency-Key": "k1"},
        ),
        lambda: an.post(
            f"/workspaces/{room['workspace']}/quizzes",
            json={"difficulty": "easy", "count": 5, "types": ["true_false"]},
            headers={"Idempotency-Key": "k1"},
        ),
    ]
    for number, send in enumerate(requests, start=1):
        first, second = send(), send()
        assert first.status_code == second.status_code == 201, first.text
        assert first.json() == second.json()
        assert counters(services) == (0, number)
    messages = an.get(f"/conversations/{room['conversation']}/messages").json()["items"]
    assert len(messages) == 2


def test_an_abstained_answer_is_replayed_too(an: User, room: dict[str, str]):
    first, second = (ask(an, room, "k1", "zzz qqq xxx") for _ in range(2))
    assert first.json() == second.json()


def test_a_key_in_progress_is_a_conflict(an: User, room: dict[str, str], services: Services):
    target = UUID(room["conversation"])
    usage.begin(services, user_id(an), "chat", key="k1", target=target)
    response = ask(an, room, "k1")
    assert (response.status_code, response.json()["code"]) == (409, "request_in_progress")
    assert counters(services) == (1, 0)


def test_concurrent_requests_with_one_key_run_once(an: User, services: Services):
    owner, target = user_id(an), uuid4()

    def attempt(_: int) -> str:
        try:
            usage.begin(services, owner, "chat", key="k1", target=target)
        except AppError as exc:
            return exc.code
        return "started"

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(attempt, range(8)))
    assert sorted(results) == ["request_in_progress"] * 7 + ["started"]
    assert counters(services) == (1, 0)


def test_a_failed_request_can_be_repeated_with_the_same_key(
    an: User, room: dict[str, str], services: Services, monkeypatch: pytest.MonkeyPatch
):
    def down(*_: object, **__: object) -> None:
        raise provider_unavailable()

    with monkeypatch.context() as patch:
        patch.setattr(services.ai, "answer", down)
        assert ask(an, room, "k1").status_code == 503
    assert ask(an, room, "k1").status_code == 201
    assert counters(services) == (0, 2)


def test_a_key_is_bound_to_its_target_and_learner(
    an: User, binh: User, room: dict[str, str], services: Services
):
    first = ask(an, room, "k1").json()
    other = {**room, "conversation": conversation(an, room["workspace"])}
    assert ask(an, other, "k1").json()["answer"]["id"] != first["answer"]["id"]
    assert ask(binh, room, "k1").status_code == 404


def test_a_key_that_is_too_long_is_rejected(an: User, room: dict[str, str]):
    assert ask(an, room, "k" * 101).status_code == 422


def test_a_reservation_left_by_a_crash_is_counted_as_used(an: User, services: Services):
    owner = user_id(an)
    usage.begin(services, owner, "summary", units=3)
    with services.database.session() as session:
        session.execute(update(UsageEvent).values(created_at=datetime.now(UTC) - usage.STALE_AFTER))
    with usage.begin(services, owner, "chat"):
        pass
    assert counters(services) == (0, 3)
    assert counters(services, f"user:{owner}") == (0, 3)


def test_a_long_summary_reserves_all_its_calls_first(
    an: User, room: dict[str, str], services: Services, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr("app.modules.summaries.service.BATCH_WORDS", 1)
    upload(an, room["workspace"], "dai.txt", ("Một câu dài. " * 900).encode())
    drain(services)
    document = an.get(f"/workspaces/{room['workspace']}/documents").json()["items"][0]
    used = counters(services)[1]
    services.settings.user_daily_generation_limit = used + 1
    assert summarize(an, document["id"]).status_code == 429
    assert counters(services) == (0, used)


def test_ingestion_counts_embedding_batches_separately(
    an: User, room: dict[str, str], services: Services, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr("app.modules.ingestion.pipeline.EMBEDDING_BATCH", 1)
    upload(an, room["workspace"], "dai.txt", ("Một câu dài để chia đoạn. " * 400).encode())
    drain(services)
    document = an.get(f"/workspaces/{room['workspace']}/documents").json()["items"][0]
    assert document["status"] == "ready"
    assert counters(services, operation="embedding")[1] > 1
    assert counters(services) == (0, 1)


@pytest.mark.parametrize(
    ("limit", "code"),
    [
        ("user_daily_generation_limit", "quota_exceeded"),
        ("global_daily_embedding_limit", "service_quota_exceeded"),
    ],
)
def test_a_document_waits_for_the_next_day_when_the_quota_is_used_up(
    an: User, services: Services, limit: str, code: str
):
    setattr(services.settings, limit, 0)
    workspace_id = workspace(an)
    upload(an, workspace_id, data=TEXT)
    assert run_next_job(services)
    assert not run_next_job(services)
    document = an.get(f"/workspaces/{workspace_id}/documents").json()["items"][0]
    assert (document["status"], document["error_code"]) == ("queued", code)
    assert counters(services) == (0, 0)

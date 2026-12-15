import pytest
from sqlalchemy import func, select

from app.adapters.ai.base import InvalidAIOutput, Passage, SectionDraft, Statement
from app.core.container import Services
from app.models import Summary
from app.modules.summaries import service as summaries
from tests import files
from tests.conftest import User
from tests.integration.test_chat import ask, conversation
from tests.integration.test_documents import upload, workspace
from tests.integration.test_ingestion import drain

MODES = ["quick", "detailed", "key_concepts", "exam_review"]


@pytest.fixture
def pdf(an: User, services: Services) -> str:
    body = upload(an, workspace(an), "mat-ma.pdf", files.pdf()).json()
    drain(services)
    return body["document"]["id"]


def summarize(user: User, document_id: str, mode: str = "quick"):
    return user.post(f"/documents/{document_id}/summaries", json={"mode": mode})


def saved(user: User, document_id: str) -> list[dict]:
    response = user.get(f"/documents/{document_id}", params={"include": "summaries"})
    return response.json()["summaries"]


@pytest.mark.parametrize("mode", MODES)
def test_every_point_cites_a_real_location(an: User, pdf: str, mode: str):
    response = summarize(an, pdf, mode)
    assert response.status_code == 201, response.text
    summary = response.json()
    assert summary["mode"] == mode
    numbers = [citation["number"] for citation in summary["citations"]]
    assert numbers == list(range(1, len(numbers) + 1))
    assert {citation["page_start"] for citation in summary["citations"]} <= {1, 2, 3}
    assert summary["sections"]
    for section in summary["sections"]:
        assert section["heading"]
        for point in section["points"]:
            assert any(f"[{number}]" in point for number in numbers)


def test_the_summary_is_saved_and_replaced_per_mode(an: User, pdf: str):
    assert an.get(f"/documents/{pdf}").json()["summaries"] is None
    assert saved(an, pdf) == []
    summarize(an, pdf, "quick")
    second = summarize(an, pdf, "quick").json()
    detailed = summarize(an, pdf, "detailed").json()
    assert saved(an, pdf) == [detailed, second]


def test_a_long_document_is_read_in_bounded_batches(
    an: User, services: Services, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(summaries, "BATCH_WORDS", 800)
    text = "\n\n".join(
        " ".join(f"Phần {part} câu {n} nói về mật mã khóa công khai." for n in range(120))
        for part in range(3)
    )
    body = upload(an, workspace(an), data=text.encode()).json()
    drain(services)
    calls: list[list[Passage]] = []
    original = services.ai.summarize

    def spy(passages: list[Passage], *, mode: str, locale: str) -> list[SectionDraft]:
        calls.append(passages)
        return original(passages, mode=mode, locale=locale)

    monkeypatch.setattr(services.ai, "summarize", spy)
    summary = summarize(an, body["document"]["id"], "detailed").json()
    assert len(calls) > 2
    for passages in calls:
        assert sum(len(passage.text.split()) for passage in passages) <= 800
    # The last call combines notes, yet citations still lead to passages of the document.
    content = an.get(f"/documents/{body['document']['id']}", params={"include": "content"}).json()
    known = {part["chunk_id"] for part in content["content"]}
    assert {citation["chunk_id"] for citation in summary["citations"]} <= known
    assert len(summary["citations"]) > 1


def test_unsupported_points_are_dropped_and_an_empty_result_fails(
    an: User, pdf: str, services: Services, monkeypatch: pytest.MonkeyPatch
):
    drafts = [SectionDraft("Mục", [Statement("Có nguồn.", [2]), Statement("Bịa.", [99])])]
    monkeypatch.setattr(services.ai, "summarize", lambda passages, **_: drafts)
    assert summarize(an, pdf).json()["sections"] == [
        {"heading": "Mục", "points": ["Có nguồn [1]."]}
    ]
    drafts[:] = [SectionDraft("Mục", [Statement("Bịa.", [99])])]
    response = summarize(an, pdf, "detailed")
    assert (response.status_code, response.json()["code"]) == (503, "ai_invalid_output")
    assert len(saved(an, pdf)) == 1


def test_a_provider_failure_saves_nothing(
    an: User, pdf: str, services: Services, monkeypatch: pytest.MonkeyPatch
):
    def broken(passages: list[Passage], **_: object) -> list[SectionDraft]:
        raise InvalidAIOutput("bad")

    monkeypatch.setattr(services.ai, "summarize", broken)
    assert summarize(an, pdf).status_code == 503
    assert saved(an, pdf) == []


def test_access_and_state_rules(an: User, binh: User, pdf: str):
    assert summarize(binh, pdf).status_code == 404
    assert summarize(an, pdf, "poem").status_code == 422
    waiting = upload(an, workspace(an, "Khác")).json()["document"]["id"]
    assert summarize(an, waiting).json()["code"] == "document_not_ready"
    an.patch("/me", json={"consent": False})
    assert summarize(an, pdf).json()["code"] == "consent_required"


def test_deleting_the_document_during_generation_saves_nothing(
    an: User, pdf: str, services: Services, monkeypatch: pytest.MonkeyPatch
):
    original = services.ai.summarize

    def delete_first(passages: list[Passage], **options: str) -> list[SectionDraft]:
        an.delete(f"/documents/{pdf}")
        return original(passages, **options)

    monkeypatch.setattr(services.ai, "summarize", delete_first)
    assert summarize(an, pdf).status_code == 404
    with services.database.session() as session:
        assert session.scalar(select(func.count()).select_from(Summary)) == 0


def test_deleting_a_document_withdraws_the_answers_that_cited_it(
    an: User, services: Services, monkeypatch: pytest.MonkeyPatch
):
    workspace_id = workspace(an)
    body = upload(an, workspace_id, "mat-ma.pdf", files.pdf()).json()
    upload(an, workspace_id, "su.txt", "Nhà Lý dời đô về Thăng Long năm 1010.".encode())
    drain(services)
    conversation_id = conversation(an, workspace_id)
    ask(an, conversation_id)
    ask(an, conversation_id, "Nhà Lý dời đô về Thăng Long năm nào?")

    original = services.ai.answer

    def delete_first(*args: object, **options: object):
        an.delete(f"/documents/{body['document']['id']}")
        return original(*args, **options)

    with monkeypatch.context() as patch:
        patch.setattr(services.ai, "answer", delete_first)
        assert ask(an, conversation_id).json()["code"] == "source_changed"

    items = an.get(f"/conversations/{conversation_id}/messages").json()["items"]
    answers = [item for item in items if item["role"] == "assistant"]
    assert [(item["status"], item["text"] != "") for item in answers] == [
        ("answered", True),
        ("source_deleted", False),
    ]

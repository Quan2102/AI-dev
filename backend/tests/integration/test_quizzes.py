import pytest
from sqlalchemy import func, select

from app.core.container import Services
from app.models import Question, QuestionSource, Quiz, Topic, TopicSource
from tests import files
from tests.conftest import User
from tests.integration.test_documents import upload, workspace
from tests.integration.test_ingestion import drain


@pytest.fixture
def rsa(an: User, services: Services) -> str:
    workspace_id = workspace(an)
    upload(an, workspace_id, "mat-ma.docx", files.docx_file())
    drain(services)
    return workspace_id


def generate(user: User, workspace_id: str, **changes: object):
    body = {"difficulty": "medium", "count": 5, "types": ["mcq", "true_false"], **changes}
    return user.post(f"/workspaces/{workspace_id}/quizzes", json=body)


def topics(services: Services) -> dict[str, str]:
    with services.database.session() as session:
        return {topic.label: str(topic.id) for topic in session.scalars(select(Topic))}


def count(services: Services, model: type) -> int:
    with services.database.session() as session:
        return session.scalar(select(func.count()).select_from(model)) or 0


def test_processing_finds_topics_and_merges_them_within_a_workspace(
    an: User, rsa: str, services: Services
):
    first = topics(services)
    assert set(first) == {"RSA", "AES"}
    more = files.docx_file([("rsa", files.RSA_PAGES[1]), ("Chữ ký số", files.RSA_PAGES[0])])
    upload(an, rsa, "them.docx", more)
    drain(services)
    merged = topics(services)
    assert set(merged) == {"RSA", "AES", "Chữ ký số"}
    assert merged["RSA"] == first["RSA"]  # the identifier is stable
    upload(an, workspace(an, "Khác"), "them.docx", more)
    drain(services)
    assert count(services, Topic) == 5


@pytest.mark.parametrize("types", [["mcq"], ["true_false"], ["mcq", "true_false"]])
def test_a_quiz_is_stored_with_sources_and_never_returns_its_key(
    an: User, rsa: str, services: Services, types: list[str]
):
    response = generate(an, rsa, types=types)
    assert response.status_code == 201, response.text
    body = response.json()
    assert (body["difficulty"], body["question_count"]) == ("medium", 5)
    assert {topic["label"] for topic in body["topics"]} <= {"RSA", "AES"}
    for secret in ("correct", "explanation", "prompt"):
        assert secret not in response.text
    with services.database.session() as session:
        questions = session.scalars(select(Question).order_by(Question.ordinal)).all()
        assert {question.type for question in questions} <= set(types)
        cited = set(session.scalars(select(QuestionSource.question_id)))
        assert cited == {question.id for question in questions}
    listed = an.get(f"/workspaces/{rsa}/quizzes")
    assert [item["id"] for item in listed.json()["items"]] == [body["id"]]
    assert "correct" not in listed.text


def test_one_topic_can_be_chosen(an: User, binh: User, rsa: str, services: Services):
    topic_id = topics(services)["AES"]
    body = generate(an, rsa, topic_id=topic_id).json()
    assert [topic["label"] for topic in body["topics"]] == ["AES"]
    assert generate(an, workspace(an, "Khác"), topic_id=topic_id).status_code == 404
    assert generate(binh, rsa).status_code == 404


def test_a_second_quiz_asks_different_questions(an: User, rsa: str, services: Services):
    generate(an, rsa)
    generate(an, rsa)
    with services.database.session() as session:
        prints = session.scalars(select(Question.fingerprint)).all()
    assert len(set(prints)) == len(prints) == 10


def test_a_workspace_without_enough_text_is_refused(an: User, services: Services):
    workspace_id = workspace(an)
    assert generate(an, workspace_id).json()["code"] == "no_ready_documents"
    upload(an, workspace_id, data="RSA là hệ mật mã.".encode())
    drain(services)
    response = generate(an, workspace_id)
    assert (response.status_code, response.json()["code"]) == (409, "not_enough_content")


@pytest.mark.parametrize(
    "changes",
    [{"count": 4}, {"count": 11}, {"types": []}, {"types": ["essay"]}, {"difficulty": "extreme"}],
)
def test_request_limits(an: User, rsa: str, changes: dict):
    assert generate(an, rsa, **changes).status_code == 422


def test_invalid_output_is_retried_once_then_fails_without_saving(
    an: User, rsa: str, services: Services, monkeypatch: pytest.MonkeyPatch
):
    calls = []
    original = services.ai.quiz

    def short(*args: object, **options: object):
        calls.append(1)
        return original(*args, **options)[:2]

    monkeypatch.setattr(services.ai, "quiz", short)
    assert generate(an, rsa).json()["code"] == "ai_invalid_output"
    assert len(calls) == 2
    assert count(services, Quiz) == 0


def test_deleting_the_source_removes_quizzes_and_empty_topics(
    an: User, rsa: str, services: Services
):
    upload(an, rsa, "them.docx", files.docx_file([("RSA", files.RSA_PAGES[1] * 3)]))
    drain(services)
    generate(an, rsa, topic_id=topics(services)["AES"])
    document = next(
        item
        for item in an.get(f"/workspaces/{rsa}/documents").json()["items"]
        if item["filename"] == "mat-ma.docx"
    )
    an.delete(f"/documents/{document['id']}")
    assert an.get(f"/workspaces/{rsa}/quizzes").json()["items"] == []
    # RSA still has text in the other document; AES has none left.
    assert set(topics(services)) == {"RSA"}
    assert count(services, TopicSource) > 0

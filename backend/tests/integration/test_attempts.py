from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import func, select

from app.core.container import Services
from app.models import Attempt, Question
from tests.conftest import User
from tests.integration.test_documents import workspace
from tests.integration.test_quizzes import generate, rsa  # noqa: F401  (fixture)


@pytest.fixture
def quiz_id(an: User, rsa: str) -> str:  # noqa: F811
    return generate(an, rsa).json()["id"]


def start(user: User, quiz_id: str):
    return user.post(f"/quizzes/{quiz_id}/attempts")


def key(services: Services, quiz_id: str) -> dict[str, str]:
    with services.database.session() as session:
        questions = session.scalars(select(Question).where(Question.quiz_id == quiz_id))
        return {str(question.id): question.correct_answer for question in questions}


def wrong(attempt: dict, question_id: str, correct: str) -> str:
    question = next(item for item in attempt["questions"] if item["id"] == question_id)
    return next(option["id"] for option in question["options"] if option["id"] != correct)


def save(user: User, attempt_id: str, answers: dict):
    return user.patch(f"/attempts/{attempt_id}", json={"answers": answers})


def test_an_open_attempt_is_resumed_and_hides_the_key(an: User, quiz_id: str, services: Services):
    first = start(an, quiz_id)
    assert first.status_code == 201
    attempt = first.json()
    assert (attempt["state"], attempt["score"], len(attempt["questions"])) == (
        "in_progress",
        None,
        5,
    )
    question_id, answer = next(iter(key(services, quiz_id).items()))
    saved = save(an, attempt["id"], {question_id: answer})
    assert saved.status_code == 200
    again = start(an, quiz_id)
    assert (again.status_code, again.json()["id"]) == (200, attempt["id"])
    responses = {item["id"]: item["response"] for item in again.json()["questions"]}
    assert responses[question_id] == answer
    assert list(responses.values()).count(None) == 4
    for response in (first, saved, again, an.get(f"/attempts/{attempt['id']}")):
        for question in response.json()["questions"]:
            for secret in ("correct_answer", "correct", "explanation", "citations"):
                assert question[secret] is None


def test_submission_grades_on_the_server_and_reveals_the_review(
    an: User, quiz_id: str, services: Services
):
    attempt = start(an, quiz_id).json()
    answers = key(services, quiz_id)
    ids = list(answers)
    save(an, attempt["id"], {question_id: answers[question_id] for question_id in ids[:3]})
    save(an, attempt["id"], {ids[3]: wrong(attempt, ids[3], answers[ids[3]])})
    result = an.post(f"/attempts/{attempt['id']}/submit")
    assert result.status_code == 200
    body = result.json()
    assert (body["state"], body["score"]) == ("submitted", 60)
    assert body["submitted_at"]
    review = {question["id"]: question for question in body["questions"]}
    assert [review[question_id]["correct"] for question_id in ids].count(True) == 3
    assert review[ids[4]]["response"] is None  # an unanswered question counts as wrong
    assert review[ids[4]]["correct"] is False
    for question in body["questions"]:
        assert question["correct_answer"] == answers[question["id"]]
        assert question["explanation"]
        assert question["citations"][0]["filename"] == "mat-ma.docx"
    assert an.get(f"/attempts/{attempt['id']}").json() == body


def test_an_answer_can_be_changed_or_cleared_until_submission(
    an: User, quiz_id: str, services: Services
):
    attempt = start(an, quiz_id).json()
    question_id, answer = next(iter(key(services, quiz_id).items()))
    save(an, attempt["id"], {question_id: answer})
    cleared = save(an, attempt["id"], {question_id: None}).json()
    assert {question["response"] for question in cleared["questions"]} == {None}


def test_a_submitted_attempt_is_final(an: User, quiz_id: str, services: Services):
    attempt = start(an, quiz_id).json()
    question_id, answer = next(iter(key(services, quiz_id).items()))
    path = f"/attempts/{attempt['id']}"
    assert an.post(f"{path}/submit").json()["score"] == 0
    for response in (an.post(f"{path}/submit"), save(an, attempt["id"], {question_id: answer})):
        assert (response.status_code, response.json()["code"]) == (409, "already_submitted")
    assert an.get(path).json()["score"] == 0
    # Practising again starts a separate attempt.
    assert start(an, quiz_id).status_code == 201


def test_parallel_submissions_grade_once(an: User, quiz_id: str):
    attempt = start(an, quiz_id).json()
    with ThreadPoolExecutor(5) as pool:
        codes = list(
            pool.map(lambda _: an.post(f"/attempts/{attempt['id']}/submit").status_code, range(5))
        )
    assert sorted(codes) == [200, 409, 409, 409, 409]


def test_parallel_starts_open_one_attempt(an: User, quiz_id: str, services: Services):
    with ThreadPoolExecutor(5) as pool:
        attempts = list(pool.map(lambda _: start(an, quiz_id), range(5)))
    assert {response.status_code for response in attempts} <= {200, 201}
    assert len({response.json()["id"] for response in attempts}) == 1
    with services.database.session() as session:
        assert session.scalar(select(func.count()).select_from(Attempt)) == 1


def test_answers_must_belong_to_the_quiz(an: User, quiz_id: str, rsa: str):  # noqa: F811
    attempt = start(an, quiz_id).json()
    question = attempt["questions"][0]
    other = start(an, generate(an, rsa).json()["id"]).json()["questions"][0]
    for answers in ({other["id"]: "a"}, {question["id"]: "z"}, {"not-an-id": "a"}):
        assert save(an, attempt["id"], answers).status_code == 422


def test_attempts_are_private(an: User, binh: User, quiz_id: str):
    attempt = start(an, quiz_id).json()
    path = f"/attempts/{attempt['id']}"
    assert start(binh, quiz_id).status_code == 404
    assert binh.get(path).status_code == 404
    assert save(binh, attempt["id"], {}).status_code == 404
    assert binh.post(f"{path}/submit").status_code == 404
    workspace(binh, "Của Bình")


def test_the_quiz_list_shows_progress(an: User, rsa: str, quiz_id: str):  # noqa: F811
    def listed() -> dict:
        return an.get(f"/workspaces/{rsa}/quizzes").json()["items"][0]

    assert listed()["attempts"] == []
    first = start(an, quiz_id).json()
    assert [(a["id"], a["state"]) for a in listed()["attempts"]] == [(first["id"], "in_progress")]
    an.post(f"/attempts/{first['id']}/submit")
    second = start(an, quiz_id).json()
    attempts = listed()["attempts"]
    assert [(a["id"], a["score"]) for a in attempts] == [(second["id"], None), (first["id"], 0)]

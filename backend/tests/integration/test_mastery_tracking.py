from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import func, select

from app.core.container import Services
from app.models import Mastery, MasteryEvent
from tests import files
from tests.conftest import User
from tests.integration.test_attempts import key, save, start, wrong
from tests.integration.test_documents import upload, workspace
from tests.integration.test_ingestion import drain
from tests.integration.test_quizzes import generate, topics


@pytest.fixture
def study(an: User, services: Services) -> str:
    workspace_id = workspace(an)
    upload(an, workspace_id, "mat-ma.docx", files.docx_file())
    drain(services)
    return workspace_id


def mastery(user: User, workspace_id: str) -> dict[str, dict]:
    response = user.get(f"/workspaces/{workspace_id}/mastery")
    assert response.status_code == 200, response.text
    return {item["topic"]["label"]: item for item in response.json()["items"]}


def take(user: User, services: Services, quiz_id: str, right: int) -> dict:
    """Answer the first `right` questions correctly and the others wrongly."""
    attempt = start(user, quiz_id).json()
    answers = key(services, quiz_id)
    chosen = {
        question["id"]: answers[question["id"]]
        if index < right
        else wrong(attempt, question["id"], answers[question["id"]])
        for index, question in enumerate(attempt["questions"])
    }
    save(user, attempt["id"], chosen)
    return user.post(f"/attempts/{attempt['id']}/submit").json()


def quiz_on(user: User, services: Services, workspace_id: str, label: str) -> str:
    return generate(user, workspace_id, topic_id=topics(services)[label]).json()["id"]


def test_an_unassessed_topic_is_unknown_and_not_zero(an: User, study: str):
    items = mastery(an, study)
    assert set(items) == {"RSA", "AES"}
    assert (items["RSA"]["score"], items["RSA"]["band"]) == (None, None)
    assert (items["RSA"]["evidence_count"], items["RSA"]["history"]) == (0, [])
    source = items["RSA"]["sources"][0]
    assert (source["filename"], source["section"], source["page_start"]) == (
        "mat-ma.docx",
        "RSA",
        None,
    )


def test_a_submitted_attempt_updates_only_the_tested_topic(
    an: User, study: str, services: Services
):
    quiz_id = quiz_on(an, services, study, "RSA")
    attempt = start(an, quiz_id).json()
    assert mastery(an, study)["RSA"]["score"] is None  # starting is not evidence
    an.post(f"/attempts/{attempt['id']}/submit")
    assert mastery(an, study)["RSA"]["score"] == 0

    take(an, services, quiz_id, right=4)
    item = mastery(an, study)["RSA"]
    assert (item["score"], item["band"]) == (24, "needs_review")  # 0.7 x 0 + 0.3 x 80
    assert [event["score"] for event in item["history"]] == [0, 24]
    assert item["assessed_at"] == item["history"][-1]["assessed_at"]
    assert mastery(an, study)["AES"]["score"] is None


def test_repeating_a_quiz_does_not_add_evidence(an: User, study: str, services: Services):
    quiz_id = quiz_on(an, services, study, "RSA")
    for _ in range(2):
        take(an, services, quiz_id, right=5)
    item = mastery(an, study)["RSA"]
    assert (item["evidence_count"], item["low_confidence"]) == (5, False)


def test_a_second_submission_does_not_count_again(an: User, study: str, services: Services):
    attempt = start(an, quiz_on(an, services, study, "RSA")).json()
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda _: an.post(f"/attempts/{attempt['id']}/submit"), range(4)))
    assert len(mastery(an, study)["RSA"]["history"]) == 1


def test_parallel_attempts_on_one_topic_are_both_counted(an: User, study: str, services: Services):
    ids = [
        start(an, quiz_on(an, services, study, "RSA")).json()["id"],
        start(an, quiz_on(an, services, study, "RSA")).json()["id"],
    ]
    with ThreadPoolExecutor(2) as pool:
        codes = list(pool.map(lambda i: an.post(f"/attempts/{i}/submit").status_code, ids))
    assert codes == [200, 200]
    item = mastery(an, study)["RSA"]
    assert (len(item["history"]), item["evidence_count"]) == (2, 10)


def test_mastery_is_private(binh: User, study: str):
    assert binh.get(f"/workspaces/{study}/mastery").status_code == 404


def test_deleting_a_source_recomputes_the_score_from_what_remains(
    an: User, study: str, services: Services
):
    kept = quiz_on(an, services, study, "RSA")
    take(an, services, kept, right=5)
    more = upload(
        an, study, "them.docx", files.docx_file([("RSA", files.RSA_PAGES[1] * 2)])
    ).json()["document"]["id"]
    drain(services)
    # Passages are drawn at random, so several quizzes make a second source all but certain.
    for _ in range(4):
        take(an, services, quiz_on(an, services, study, "RSA"), right=0)
    before = mastery(an, study)["RSA"]
    assert before["score"] < 100
    an.delete(f"/documents/{more}")
    after = mastery(an, study)["RSA"]
    remaining = an.get(f"/workspaces/{study}/quizzes").json()["items"]
    expected = 100.0
    for _ in range(len(remaining) - 1):
        expected *= 0.7
    assert after["score"] == pytest.approx(expected, abs=0.1)
    assert len(after["history"]) == len(remaining)


def test_deleting_the_only_source_removes_the_topic(an: User, study: str, services: Services):
    take(an, services, quiz_on(an, services, study, "RSA"), right=3)
    document = an.get(f"/workspaces/{study}/documents").json()["items"][0]
    an.delete(f"/documents/{document['id']}")
    assert mastery(an, study) == {}
    with services.database.session() as session:
        for model in (Mastery, MasteryEvent):
            assert session.scalar(select(func.count()).select_from(model)) == 0

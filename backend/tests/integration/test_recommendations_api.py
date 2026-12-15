from app.core.container import Services
from tests.conftest import User
from tests.integration.test_documents import upload, workspace
from tests.integration.test_mastery_tracking import (  # noqa: F401  (fixture)
    quiz_on,
    study,
    take,
)
from tests.integration.test_quizzes import topics


def recommendations(user: User, workspace_id: str) -> list[dict]:
    response = user.get(f"/workspaces/{workspace_id}/recommendations")
    assert response.status_code == 200, response.text
    return response.json()["items"]


def test_new_topics_are_recommended_for_diagnosis(an: User, study: str, services: Services):  # noqa: F811
    items = recommendations(an, study)
    assert {item["topic"]["label"] for item in items} == {"RSA", "AES"}
    first = items[0]
    assert (first["kind"], first["score"], first["evidence_count"]) == ("diagnose", None, 0)
    assert first["quiz"] == {
        "topic_id": first["topic"]["id"],
        "difficulty": "medium",
        "count": 5,
    }
    assert first["reading"]["filename"] == "mat-ma.docx"
    assert first["reading"]["section"] == first["topic"]["label"]


def test_the_ranking_explains_itself_and_follows_reassessment(
    an: User,
    study: str,  # noqa: F811
    services: Services,
):
    quiz_id = quiz_on(an, services, study, "RSA")
    take(an, services, quiz_id, right=1)
    first = recommendations(an, study)[0]
    assert (first["topic"]["label"], first["kind"]) == ("RSA", "review")
    assert (first["score"], first["evidence_count"], first["low_confidence"]) == (20, 5, False)
    assert first["assessed_at"]

    take(an, services, quiz_on(an, services, study, "AES"), right=5)
    for _ in range(3):
        take(an, services, quiz_id, right=5)
    ranked = [
        (item["topic"]["label"], item["kind"], item["score"]) for item in recommendations(an, study)
    ]
    assert ranked == [("RSA", "develop", 72.6), ("AES", "refresh", 100)]


def test_the_suggested_quiz_can_be_created(an: User, study: str, services: Services):  # noqa: F811
    suggestion = recommendations(an, study)[0]["quiz"]
    body = {**suggestion, "types": ["mcq", "true_false"]}
    created = an.post(f"/workspaces/{study}/quizzes", json=body)
    assert created.status_code == 201
    assert created.json()["topics"][0]["id"] == suggestion["topic_id"]


def test_nothing_is_recommended_without_processed_documents(an: User, services: Services):
    workspace_id = workspace(an)
    assert recommendations(an, workspace_id) == []
    upload(an, workspace_id)
    assert recommendations(an, workspace_id) == []
    assert topics(services) == {}


def test_recommendations_are_private(binh: User, study: str):  # noqa: F811
    assert binh.get(f"/workspaces/{study}/recommendations").status_code == 404

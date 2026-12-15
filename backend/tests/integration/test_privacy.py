import json

import pytest
from sqlalchemy import func, select

from app.core.container import Services
from app.core.db import Base
from app.core.errors import AppError
from app.models import DailyUsage
from tests import files
from tests.conftest import User
from tests.integration.test_attempts import key, start
from tests.integration.test_chat import ask, conversation
from tests.integration.test_documents import stored_files, upload, workspace
from tests.integration.test_ingestion import drain
from tests.integration.test_quizzes import generate
from tests.integration.test_summaries import summarize


@pytest.fixture
def history(an: User, services: Services) -> dict[str, str]:
    """One of everything that a learner can create."""
    workspace_id = workspace(an, "Mật mã học")
    document = upload(an, workspace_id, "mat-ma.docx", files.docx_file()).json()["document"]
    drain(services)
    ask(an, conversation(an, workspace_id))
    summarize(an, document["id"])
    quiz_id = generate(an, workspace_id).json()["id"]
    attempt = start(an, quiz_id).json()
    return {"workspace": workspace_id, "quiz": quiz_id, "attempt": attempt["id"]}


def test_export_contains_the_learners_data(an: User, binh: User, history: dict[str, str]):
    an.post(f"/attempts/{history['attempt']}/submit")
    workspace(binh, "Riêng của Bình")
    response = an.get("/me/export")
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    data = response.json()
    assert data["account"]["email"] == an.email
    assert [item["title"] for item in data["workspaces"]] == ["Mật mã học"]
    exported = data["workspaces"][0]
    document = exported["documents"][0]
    assert document["filename"] == "mat-ma.docx"
    assert "modulus n" in " ".join(part["text"] for part in document["content"])
    assert document["summaries"][0]["sections"]
    messages = exported["conversations"][0]["messages"]
    assert [message["role"] for message in messages] == ["user", "assistant"]
    assert exported["quizzes"][0]["attempts"][0]["score"] == 0
    assert exported["quizzes"][0]["attempts"][0]["questions"][0]["correct_answer"]
    assert any(item["score"] == 0 for item in exported["mastery"])
    text = response.text
    assert "Riêng của Bình" not in text
    for internal in ("object_key", "embedding", "checksum"):
        assert internal not in text


def test_export_does_not_reveal_the_key_of_an_open_attempt(
    an: User, history: dict[str, str], services: Services
):
    data = an.get("/me/export").json()
    attempt = data["workspaces"][0]["quizzes"][0]["attempts"][0]
    assert attempt["state"] == "in_progress"
    for question in attempt["questions"]:
        assert question["id"] in key(services, history["quiz"])
        assert question["correct_answer"] is None
        assert question["explanation"] is None


def test_deletion_removes_every_row_file_and_the_account(
    an: User, binh: User, history: dict[str, str], services: Services
):
    kept = workspace(binh, "Của Bình")
    with services.database.session() as session:
        user_id = an.get("/me").json()["user_id"]
        session.add(DailyUsage(scope=f"user:{user_id}", date=func.current_date(), operation="x"))
    assert an.delete("/me").status_code == 204
    assert stored_files(services) == 0
    assert an.get("/me").status_code == 401
    with pytest.raises(AppError):
        services.identity.sign_in(an.email, "test-password")
    with services.database.session() as session:
        left = {
            table.name: session.scalar(select(func.count()).select_from(table))
            for table in Base.metadata.sorted_tables
        }
        # Only the anonymous shared counters stay.
        assert set(session.scalars(select(DailyUsage.scope))) == {"global"}
    assert {name: n for name, n in left.items() if n and name != "daily_usage"} == {
        "profiles": 1,
        "workspaces": 1,
    }
    assert binh.get(f"/workspaces/{kept}").status_code == 200


def test_a_storage_failure_keeps_the_account_so_deletion_can_be_repeated(
    an: User, history: dict[str, str], services: Services, monkeypatch: pytest.MonkeyPatch
):
    def fail(key: str) -> None:
        raise AppError(503, "storage_unavailable", "down")

    with monkeypatch.context() as patch:
        patch.setattr(services.storage, "delete", fail)
        assert an.delete("/me").status_code == 503
    assert an.get("/me").status_code == 200
    assert an.delete("/me").status_code == 204
    assert stored_files(services) == 0


def test_the_sign_in_account_is_removed_last(
    an: User, history: dict[str, str], services: Services, monkeypatch: pytest.MonkeyPatch
):
    def fail(user_id: object) -> None:
        raise AppError(503, "auth_unavailable", "down")

    with monkeypatch.context() as patch:
        patch.setattr(services.identity, "delete_user", fail)
        assert an.delete("/me").status_code == 503
    assert an.get("/workspaces").json()["items"] == []
    assert an.delete("/me").status_code == 204
    assert an.get("/me").status_code == 401


def test_withdrawing_consent_stops_ai_use_but_keeps_the_data(an: User, history: dict[str, str]):
    assert an.patch("/me", json={"consent": False}).json()["consent_at"] is None
    assert generate(an, history["workspace"]).json()["code"] == "consent_required"
    assert upload(an, history["workspace"], data=b"Moi").json()["code"] == "consent_required"
    assert len(an.get("/me/export").json()["workspaces"]) == 1


def test_a_waiting_document_is_not_processed_after_consent_is_withdrawn(
    an: User, services: Services
):
    workspace_id = workspace(an)
    document = upload(an, workspace_id).json()["document"]
    an.patch("/me", json={"consent": False})
    drain(services)
    body = an.get(f"/documents/{document['id']}").json()
    assert (body["status"], body["error_code"]) == ("failed", "consent_required")


def test_the_export_is_valid_json_with_readable_vietnamese(an: User, history: dict[str, str]):
    raw = an.get("/me/export").content.decode()
    assert "Mật mã học" in raw
    assert json.loads(raw)["format"] == "studyflow-export-1"


@pytest.mark.parametrize("path", ["/workspaces/{id}", "/me"])
def test_an_upload_during_deletion_leaves_no_file_behind(
    an: User, services: Services, monkeypatch: pytest.MonkeyPatch, path: str
):
    """The second upload lands after deletion has listed the documents to remove."""
    workspace_id = workspace(an)
    upload(an, workspace_id)
    original, late = services.storage.delete, []

    def upload_meanwhile(key: str) -> None:
        if not late:
            late.append(upload(an, workspace_id, "muon.txt", b"Tai len trong luc dang xoa."))
        original(key)

    monkeypatch.setattr(services.storage, "delete", upload_meanwhile)
    assert an.delete(path.format(id=workspace_id)).status_code == 204
    assert late[0].status_code == 202
    assert stored_files(services) == 0


def test_a_workspace_created_during_account_deletion_is_removed_too(
    an: User, services: Services, monkeypatch: pytest.MonkeyPatch
):
    workspace_id = workspace(an)
    upload(an, workspace_id)
    original, late = services.storage.delete, []

    def create_meanwhile(key: str) -> None:
        if not late:
            late.append(workspace(an, "Muộn"))
            assert upload(an, late[0]).status_code == 202
        original(key)

    monkeypatch.setattr(services.storage, "delete", create_meanwhile)
    assert an.delete("/me").status_code == 204
    assert stored_files(services) == 0

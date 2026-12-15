import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import func, select

from app.core.container import Services
from app.core.errors import AppError
from app.models import Document, Job
from tests import files
from tests.conftest import User


def workspace(user: User, title: str = "Mật mã học") -> str:
    return user.post("/workspaces", json={"title": title}).json()["id"]


def upload(
    user: User, workspace_id: str, name: str = "bài giảng.txt", data: bytes | None = None
) -> Response:
    content = files.text_file() if data is None else data
    return user.post(f"/workspaces/{workspace_id}/documents", files={"file": (name, content)})


def stored_files(services: Services) -> int:
    return sum(path.is_file() for path in services.storage._root.rglob("*"))


def test_upload_is_accepted_stored_and_queued(an: User, services: Services):
    workspace_id = workspace(an)
    response = upload(an, workspace_id, data=files.text_file())
    assert response.status_code == 202, response.text
    document = response.json()["document"]
    assert document["filename"] == "bài giảng.txt"
    assert document["status"] == "queued"
    assert document["size"] == len(files.text_file())
    assert "object_key" not in document
    with services.database.session() as session:
        job = session.get_one(Job, response.json()["job_id"])
        stored = session.get_one(Document, document["id"])
    assert (job.kind, job.state, str(job.document_id)) == ("ingest", "queued", document["id"])
    assert services.storage.get(stored.object_key) == files.text_file()
    assert "giảng" not in stored.object_key
    listed = an.get(f"/workspaces/{workspace_id}/documents").json()["items"]
    assert [item["id"] for item in listed] == [document["id"]]


def test_unsupported_and_oversized_files_leave_nothing_behind(an: User, services: Services):
    workspace_id = workspace(an)
    assert upload(an, workspace_id, "a.exe", b"MZ").json()["code"] == "unsupported_file"
    limit = services.settings.max_upload_bytes
    slightly_over = upload(an, workspace_id, "a.txt", b"x" * (limit + 1))
    assert (slightly_over.status_code, slightly_over.json()["code"]) == (413, "file_too_large")
    far_over = upload(an, workspace_id, "a.txt", b"x" * (limit + 1_000_000))
    assert (far_over.status_code, far_over.json()["code"]) == (413, "file_too_large")
    assert upload(an, workspace_id, "a.txt", b"x" * limit).status_code == 202
    assert stored_files(services) == 1


def test_a_streamed_body_without_length_is_limited_too(an: User):
    def endless():
        for _ in range(400):
            yield b'{"title": "' + b"x" * 1024

    response = an.request("POST", "/workspaces", content=endless())
    assert response.status_code == 413


def test_consent_is_required_before_upload(client: TestClient):
    user = User(client, "new@test.example")
    response = upload(user, workspace(user))
    assert (response.status_code, response.json()["code"]) == (409, "consent_required")


def test_the_sixth_document_is_rejected_across_workspaces(an: User):
    first, second = workspace(an, "A"), workspace(an, "B")
    for number in range(5):
        target = first if number % 2 else second
        assert upload(an, target, data=f"Nội dung {number}".encode()).status_code == 202
    response = upload(an, first, data=b"six")
    assert (response.status_code, response.json()["code"]) == (409, "limit_reached")


def test_the_same_file_is_not_stored_twice_in_a_workspace(an: User, services: Services):
    workspace_id = workspace(an)
    assert upload(an, workspace_id).status_code == 202
    again = upload(an, workspace_id, "copy.txt")
    assert (again.status_code, again.json()["code"]) == (409, "duplicate_document")
    assert stored_files(services) == 1


def test_source_link_is_signed_and_temporary(client: TestClient, an: User):
    document = upload(an, workspace(an)).json()["document"]
    source = an.get(f"/documents/{document['id']}/source").json()
    assert set(source) == {"url", "expires_at"}
    assert client.get(source["url"]).content == files.text_file()


def test_another_learner_cannot_reach_a_document(an: User, binh: User):
    workspace_id = workspace(an)
    document_id = upload(an, workspace_id).json()["document"]["id"]
    responses = [
        binh.get(f"/workspaces/{workspace_id}/documents"),
        upload(binh, workspace_id),
        binh.get(f"/documents/{document_id}"),
        binh.get(f"/documents/{document_id}/source"),
        binh.post(f"/documents/{document_id}/retry"),
        binh.delete(f"/documents/{document_id}"),
    ]
    assert [response.status_code for response in responses] == [404] * 6
    assert an.get(f"/documents/{document_id}").status_code == 200


def test_delete_removes_the_file_and_the_record(an: User, services: Services):
    document_id = upload(an, workspace(an)).json()["document"]["id"]
    assert an.delete(f"/documents/{document_id}").status_code == 204
    assert an.get(f"/documents/{document_id}").status_code == 404
    assert stored_files(services) == 0
    with services.database.session() as session:
        assert session.scalar(select(func.count()).select_from(Document)) == 0


def test_a_failed_file_deletion_hides_the_document_and_keeps_a_job(
    an: User, services: Services, monkeypatch: pytest.MonkeyPatch
):
    workspace_id = workspace(an)
    document_id = upload(an, workspace_id).json()["document"]["id"]

    def fail(key: str) -> None:
        raise AppError(503, "storage_unavailable", "down")

    monkeypatch.setattr(services.storage, "delete", fail)
    assert an.delete(f"/documents/{document_id}").status_code == 204
    assert an.get(f"/documents/{document_id}").status_code == 404
    assert an.get(f"/workspaces/{workspace_id}/documents").json()["items"] == []
    with services.database.session() as session:
        kinds = session.scalars(select(Job.kind).where(Job.state == "queued")).all()
        assert kinds == ["delete"]


def test_deleting_a_workspace_removes_its_files(an: User, services: Services):
    workspace_id = workspace(an)
    upload(an, workspace_id)
    assert an.delete(f"/workspaces/{workspace_id}").status_code == 204
    assert stored_files(services) == 0


def test_a_workspace_survives_when_its_files_cannot_be_deleted(
    an: User, services: Services, monkeypatch: pytest.MonkeyPatch
):
    workspace_id = workspace(an)
    upload(an, workspace_id)
    with monkeypatch.context() as patch:
        patch.setattr(
            services.storage,
            "delete",
            lambda key: (_ for _ in ()).throw(AppError(503, "storage_unavailable", "down")),
        )
        assert an.delete(f"/workspaces/{workspace_id}").status_code == 503
    assert an.get(f"/workspaces/{workspace_id}").status_code == 200
    assert an.delete(f"/workspaces/{workspace_id}").status_code == 204
    assert stored_files(services) == 0


def test_retry_requeues_only_a_failed_document(an: User, services: Services):
    document_id = upload(an, workspace(an)).json()["document"]["id"]
    too_early = an.post(f"/documents/{document_id}/retry")
    assert (too_early.status_code, too_early.json()["code"]) == (409, "not_failed")
    with services.database.session() as session:
        document = session.get_one(Document, document_id)
        document.status, document.error_code = "failed", "ai_unavailable"
        session.execute(Job.__table__.update().values(state="failed"))
    response = an.post(f"/documents/{document_id}/retry")
    assert response.status_code == 202
    assert response.json()["document"]["status"] == "queued"
    assert response.json()["document"]["error_code"] is None


def test_a_file_name_with_unusable_characters_is_cleaned(an: User):
    response = upload(an, workspace(an), "ba\x00i\x1f.txt")
    assert response.status_code == 202
    assert response.json()["document"]["filename"].isprintable()

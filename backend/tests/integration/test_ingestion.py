from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.core.container import Services
from app.core.errors import AppError
from app.main import create_app
from app.models import Document, Job
from app.modules.jobs import service as jobs
from app.modules.jobs.worker import run_next_job
from tests import files
from tests.conftest import User
from tests.integration.test_documents import stored_files, upload, workspace


def drain(services: Services) -> int:
    """Run every due job, ignoring backoff delays."""
    count = 0
    while count < 20:
        with services.database.session() as session:
            session.execute(update(Job).where(Job.state == "queued").values(lease_until=None))
        if not run_next_job(services):
            break
        count += 1
    return count


def status(user: User, document_id: str) -> tuple[str, str | None]:
    body = user.get(f"/documents/{document_id}").json()
    return body["status"], body["error_code"]


def test_slides_without_text_fail_with_a_clear_code(an: User, services: Services):
    slides = files.pptx_file([("", "")])
    body = upload(an, workspace(an), "anh.pptx", slides).json()
    drain(services)
    assert status(an, body["document"]["id"]) == ("failed", "empty_text")


def test_a_document_becomes_ready(an: User, services: Services):
    body = upload(an, workspace(an), "bai.pdf", files.pdf()).json()
    assert an.get(f"/jobs/{body['job_id']}").json()["state"] == "queued"
    assert run_next_job(services) is True
    assert status(an, body["document"]["id"]) == ("ready", None)
    assert an.get(f"/documents/{body['document']['id']}").json()["page_count"] == 3
    job = an.get(f"/jobs/{body['job_id']}").json()
    assert (job["state"], job["attempts"], job["error_code"]) == ("done", 1, None)
    assert run_next_job(services) is False


def test_jobs_are_private(an: User, binh: User):
    job_id = upload(an, workspace(an)).json()["job_id"]
    assert binh.get(f"/jobs/{job_id}").status_code == 404


def test_an_unreadable_file_fails_at_once(an: User, services: Services):
    body = upload(an, workspace(an), "scan.pdf", files.pdf([""])).json()
    assert drain(services) == 1
    assert status(an, body["document"]["id"]) == ("failed", "no_text_layer")


def test_a_temporary_failure_is_retried_then_reported(
    an: User, services: Services, monkeypatch: pytest.MonkeyPatch
):
    body = upload(an, workspace(an)).json()
    document_id = body["document"]["id"]
    with monkeypatch.context() as patch:

        def fail(key: str) -> bytes:
            raise AppError(503, "storage_unavailable", "down")

        patch.setattr(services.storage, "get", fail)
        assert run_next_job(services) is True
        # Waiting for its backoff, so it is not due yet.
        assert status(an, document_id) == ("queued", None)
        assert run_next_job(services) is False
        assert drain(services) == jobs.MAX_ATTEMPTS - 1
    assert status(an, document_id) == ("failed", "storage_unavailable")

    retried = an.post(f"/documents/{document_id}/retry").json()
    assert retried["job_id"] != body["job_id"]
    drain(services)
    assert status(an, document_id) == ("ready", None)


def test_an_unexpected_error_is_not_shown_to_the_learner(
    an: User, services: Services, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
    body = upload(an, workspace(an)).json()

    def crash(key: str) -> bytes:
        raise RuntimeError("learner text in a message")

    monkeypatch.setattr(services.storage, "get", crash)
    drain(services)
    assert status(an, body["document"]["id"]) == ("failed", "processing_failed")
    assert "learner text" not in caplog.text


def test_an_expired_lease_is_taken_over_and_the_old_worker_is_fenced(an: User, services: Services):
    body = upload(an, workspace(an)).json()
    crashed = jobs.claim(services.database)
    assert crashed is not None
    assert jobs.claim(services.database) is None
    with services.database.session() as session:
        session.execute(update(Job).values(lease_until=datetime.now(UTC) - timedelta(seconds=1)))
    assert run_next_job(services) is True
    assert status(an, body["document"]["id"]) == ("ready", None)
    # The first worker wakes up again and must not change anything.
    with pytest.raises(jobs.LeaseLost), services.database.session() as session:
        jobs.hold(session, crashed)


def test_a_job_that_keeps_crashing_the_process_stops(an: User, services: Services):
    body = upload(an, workspace(an)).json()
    for _ in range(jobs.MAX_ATTEMPTS):
        assert jobs.claim(services.database) is not None
        with services.database.session() as session:
            session.execute(
                update(Job).values(lease_until=datetime.now(UTC) - timedelta(seconds=1))
            )
    assert run_next_job(services) is False
    assert status(an, body["document"]["id"]) == ("failed", "processing_failed")


def test_at_most_two_jobs_run_at_once(an: User, services: Services):
    workspace_id = workspace(an)
    for number in range(3):
        upload(an, workspace_id, data=f"Nội dung {number}".encode())
    claimed = [jobs.claim(services.database) for _ in range(3)]
    assert [job is not None for job in claimed] == [True, True, False]


def test_deletion_during_processing_wins(an: User, services: Services):
    body = upload(an, workspace(an)).json()
    running = jobs.claim(services.database)
    assert running is not None
    assert an.delete(f"/documents/{body['document']['id']}").status_code == 204
    with pytest.raises(jobs.LeaseLost), services.database.session() as session:
        jobs.hold(session, running)
    assert stored_files(services) == 0


def test_a_deferred_deletion_is_finished_by_the_worker(
    an: User, services: Services, monkeypatch: pytest.MonkeyPatch
):
    body = upload(an, workspace(an)).json()
    with monkeypatch.context() as patch:

        def fail(key: str) -> None:
            raise AppError(503, "storage_unavailable", "down")

        patch.setattr(services.storage, "delete", fail)
        an.delete(f"/documents/{body['document']['id']}")
        assert drain(services) > jobs.MAX_ATTEMPTS  # deletion never gives up
    drain(services)
    assert stored_files(services) == 0
    with services.database.session() as session:
        assert session.scalars(select(Document)).all() == []


def test_the_worker_starts_with_the_application(services: Services, an: User):
    body = upload(an, workspace(an)).json()
    settings = services.settings.model_copy(update={"app_env": "local"})
    with TestClient(create_app(settings)):
        deadline = datetime.now(UTC) + timedelta(seconds=15)
        while status(an, body["document"]["id"])[0] != "ready":
            assert datetime.now(UTC) < deadline, "the worker did not process the job"

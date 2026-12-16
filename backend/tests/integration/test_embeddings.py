import pytest
from sqlalchemy import select, text

from app.core.container import Services
from app.core.errors import AppError
from app.models import Chunk
from app.modules.jobs import service as jobs
from tests import files
from tests.conftest import User
from tests.integration.test_documents import upload, workspace
from tests.integration.test_ingestion import drain, status


def chunks(services: Services) -> list[Chunk]:
    with services.database.session() as session:
        return list(session.scalars(select(Chunk).order_by(Chunk.ordinal)))


def test_chunks_keep_locations_model_and_vectors(an: User, services: Services):
    upload(an, workspace(an), "bai.pdf", files.pdf())
    drain(services)
    stored = chunks(services)
    assert [(c.ordinal, c.page_start, c.page_end) for c in stored] == [
        (0, 1, 1),
        (1, 2, 2),
        (2, 3, 3),
    ]
    assert {c.embedding_model for c in stored} == {services.ai.embedding_model}
    assert {len(c.embedding) for c in stored} == {768}


def test_docx_chunks_have_sections_and_no_invented_pages(an: User, services: Services):
    upload(an, workspace(an), "bai.docx", files.docx_file())
    drain(services)
    assert [(c.section, c.page_start, c.page_end) for c in chunks(services)] == [
        ("RSA", None, None),
        ("AES", None, None),
    ]


def test_pptx_chunks_keep_slide_numbers_and_titles(an: User, services: Services):
    body = upload(an, workspace(an), "bai.pptx", files.pptx_file()).json()
    drain(services)
    assert an.get(f"/documents/{body['document']['id']}").json()["page_count"] == 3
    assert [(c.section, c.page_start, c.page_end) for c in chunks(services)] == [
        ("RSA", 1, 1),
        ("AES", 3, 3),
    ]


def test_processing_again_replaces_chunks_instead_of_duplicating(an: User, services: Services):
    body = upload(an, workspace(an), "bai.pdf", files.pdf()).json()
    drain(services)
    with services.database.session() as session:
        session.execute(text("UPDATE documents SET status = 'failed'"))
    an.post(f"/documents/{body['document']['id']}/retry")
    drain(services)
    assert [c.ordinal for c in chunks(services)] == [0, 1, 2]


def test_a_fenced_worker_leaves_no_chunks(
    an: User, services: Services, monkeypatch: pytest.MonkeyPatch
):
    body = upload(an, workspace(an), "bai.pdf", files.pdf()).json()
    embed = services.ai.embed

    def delete_during_embedding(texts: list[str], *, query: bool = False) -> list[list[float]]:
        an.delete(f"/documents/{body['document']['id']}")
        return embed(texts, query=query)

    monkeypatch.setattr(services.ai, "embed", delete_during_embedding)
    drain(services)
    assert chunks(services) == []


def test_a_provider_outage_fails_the_document_with_a_retryable_code(
    an: User, services: Services, monkeypatch: pytest.MonkeyPatch
):
    body = upload(an, workspace(an)).json()

    def down(texts: list[str], *, query: bool = False) -> list[list[float]]:
        raise AppError(503, "ai_unavailable", "down")

    monkeypatch.setattr(services.ai, "embed", down)
    assert drain(services) == jobs.MAX_ATTEMPTS
    assert status(an, body["document"]["id"]) == ("failed", "ai_unavailable")
    assert chunks(services) == []


def test_preview_returns_text_once_without_overlap(an: User, services: Services):
    long_text = " ".join(f"Câu số {n} nói về mật mã khóa công khai." for n in range(200))
    body = upload(an, workspace(an), data=long_text.encode()).json()
    drain(services)
    path = f"/documents/{body['document']['id']}"
    assert an.get(path).json()["content"] is None
    content = an.get(path, params={"include": "content"}).json()["content"]
    assert len(content) == len(chunks(services)) > 1
    assert " ".join(part["text"].strip() for part in content) == long_text
    assert [part["chunk_id"] for part in content] == [str(c.id) for c in chunks(services)]
    assert an.get(path, params={"include": "everything"}).status_code == 422

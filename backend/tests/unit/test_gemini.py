import json
import math

import httpx
import pytest

from app.adapters.ai.gemini import GeminiProvider
from app.core.errors import AppError


def provider(handle, sleeps: list[float] | None = None) -> GeminiProvider:
    return GeminiProvider(
        api_key="secret-key",
        generation_model="gen-model",
        embedding_model="embed-model",
        timeout=5,
        transport=httpx.MockTransport(handle),
        sleep=(sleeps if sleeps is not None else []).append,
    )


def test_embedding_request_and_normalization():
    seen = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        count = len(json.loads(request.content)["requests"])
        return httpx.Response(200, json={"embeddings": [{"values": [3.0, 4.0] * 384}] * count})

    vectors = provider(handle).embed(["một", "hai"])
    assert [len(vector) for vector in vectors] == [768, 768]
    assert math.isclose(math.hypot(*vectors[0]), 1)
    request = seen[0]
    assert request.url.path == "/v1beta/models/embed-model:batchEmbedContents"
    # The key travels in a header, so it cannot leak through a logged URL.
    assert request.headers["x-goog-api-key"] == "secret-key"
    assert "secret-key" not in str(request.url)
    body = json.loads(request.content)["requests"][0]
    assert body["taskType"] == "RETRIEVAL_DOCUMENT"
    assert body["outputDimensionality"] == 768


def test_questions_use_the_query_task_type():
    def handle(request: httpx.Request) -> httpx.Response:
        assert json.loads(request.content)["requests"][0]["taskType"] == "RETRIEVAL_QUERY"
        return httpx.Response(200, json={"embeddings": [{"values": [1.0] * 768}]})

    provider(handle).embed(["câu hỏi"], query=True)


def test_temporary_errors_are_retried_with_backoff():
    answers = [
        httpx.Response(503),
        httpx.Response(429),
        httpx.Response(200, json={"embeddings": [{"values": [1.0] * 768}]}),
    ]
    sleeps: list[float] = []
    provider(lambda request: answers.pop(0), sleeps).embed(["x"])
    assert len(sleeps) == 2
    assert sleeps[1] > sleeps[0]


@pytest.mark.parametrize("status", [400, 403, 429, 500])
def test_final_failures_are_retryable_for_the_learner_and_reveal_nothing(status: int):
    with pytest.raises(AppError) as caught:
        provider(lambda request: httpx.Response(status, text="secret-key detail")).embed(["x"])
    assert (caught.value.status, caught.value.code) == (503, "ai_unavailable")
    assert "secret" not in str(caught.value)


def test_timeouts_and_malformed_answers_are_provider_failures():
    def timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    for handle in (
        timeout,
        lambda request: httpx.Response(200, json={"embeddings": []}),
        lambda request: httpx.Response(200, json={"embeddings": [{"values": [1.0] * 3}]}),
        lambda request: httpx.Response(200, text="not json"),
    ):
        with pytest.raises(AppError) as caught:
            provider(handle).embed(["x"])
        assert caught.value.code == "ai_unavailable"

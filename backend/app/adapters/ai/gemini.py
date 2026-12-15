"""Gemini over REST. Model IDs come from configuration and must be verified before use."""

import logging
import math
import time
from collections.abc import Callable
from typing import Any

import httpx

from app.adapters.ai.base import provider_unavailable
from app.core.config import SCHEMA_EMBEDDING_DIMENSION

logger = logging.getLogger("studyflow.gemini")

RETRYABLE = {429, 500, 502, 503, 504}


class GeminiProvider:
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
    MAX_TRIES = 3

    def __init__(
        self,
        api_key: str,
        generation_model: str,
        embedding_model: str,
        timeout: float,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.embedding_model = embedding_model
        self._generation_model = generation_model
        self._sleep = sleep
        self._http = httpx.Client(
            base_url=self.BASE_URL,
            headers={"x-goog-api-key": api_key},
            timeout=timeout,
            transport=transport,
        )

    def _post(self, model: str, method: str, body: dict[str, Any]) -> dict[str, Any]:
        """Call the API with bounded retries. Response bodies are never logged."""
        status: int | str = "no response"
        for attempt in range(self.MAX_TRIES):
            if attempt:
                self._sleep(2.0**attempt)
            try:
                response = self._http.post(f"/models/{model}:{method}", json=body)
            except httpx.HTTPError as exc:
                status = type(exc).__name__
                continue
            if response.status_code == 200:
                try:
                    return response.json()
                except ValueError:
                    status = "invalid JSON"
                    break
            status = response.status_code
            if status not in RETRYABLE:
                break
        logger.warning("%s failed: %s", method, status)
        raise provider_unavailable(60 if status == 429 else 15)

    def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]:
        task = "RETRIEVAL_QUERY" if query else "RETRIEVAL_DOCUMENT"
        body = {
            "requests": [
                {
                    "model": f"models/{self.embedding_model}",
                    "content": {"parts": [{"text": text}]},
                    "taskType": task,
                    "outputDimensionality": SCHEMA_EMBEDDING_DIMENSION,
                }
                for text in texts
            ]
        }
        answer = self._post(self.embedding_model, "batchEmbedContents", body)
        vectors = [item.get("values") or [] for item in answer.get("embeddings") or []]
        if [len(vector) for vector in vectors] != [SCHEMA_EMBEDDING_DIMENSION] * len(texts):
            logger.warning("unexpected embedding shape")
            raise provider_unavailable()
        # Shortened Gemini embeddings are not unit length.
        return [_unit(vector) for vector in vectors]


def _unit(vector: list[float]) -> list[float]:
    length = math.hypot(*vector)
    if length == 0:
        raise provider_unavailable()
    return [value / length for value in vector]

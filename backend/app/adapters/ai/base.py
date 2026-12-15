"""Contract between the domain and any AI provider.

Provider output is untrusted. Domain modules validate it before storing or showing it.
"""

from typing import Protocol

from app.core.errors import AppError


def provider_unavailable(retry_after: int = 15) -> AppError:
    return AppError(
        503, "ai_unavailable", "The AI service is unavailable. Try again.", retry_after=retry_after
    )


class AIProvider(Protocol):
    embedding_model: str

    def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]:
        """Return one unit vector per text. `query` marks a question rather than a passage."""
